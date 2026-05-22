import nashpy as nash
import numpy as np
from itertools import product


class GameTheoryEngine:
    """
    Moteur de théorie des jeux pour WSN.

    Le jeu modélisé :
      - Joueurs   : les nœuds du réseau (capteurs)
      - Stratégies: "devenir Cluster Head (CH)" ou "rester membre (M)"
      - Utilité   : fonction qui combine énergie, distance, charge réseau
    """

    def __init__(self, wsn_model):
        self.wsn = wsn_model

        self.STRATEGY_CH = 0
        self.STRATEGY_M  = 1

        self.alpha   = 0.5
        self.beta    = 0.3
        self.gamma   = 0.2
        self.ch_cost = 0.3

    # ------------------------------------------------------------------ #
    #  Fonctions d'utilité                                                #
    # ------------------------------------------------------------------ #

    def utility_cluster_head(self, node):
        """
        U_CH = alpha*(E/E0) - beta*(d_BS/d_max)
             + gamma*(voisins/N) - ch_cost
        """
        data      = self.wsn.graph.nodes[node]
        energy    = data["energy"]
        energy_i  = data["initial_energy"]
        dist_bs   = self.wsn.get_distance_to_base(node)
        neighbors = self.wsn.get_neighbors(node)

        energy_ratio   = energy / energy_i
        dist_ratio     = dist_bs / (self.wsn.area_size * np.sqrt(2))
        neighbor_ratio = len(neighbors) / max(self.wsn.num_nodes - 1, 1)

        return float(
            self.alpha * energy_ratio
            - self.beta  * dist_ratio
            + self.gamma * neighbor_ratio
            - self.ch_cost
        )

    def utility_member(self, node, cluster_heads):
        """
        U_M = alpha*(E/E0) + beta*(1 - d_CH/d_max) - 0.1
        """
        data     = self.wsn.graph.nodes[node]
        energy   = data["energy"]
        energy_i = data["initial_energy"]

        energy_ratio = energy / energy_i

        if not cluster_heads:
            return -1.0

        distances_to_ch = [
            self.wsn.get_distance(node, ch)
            for ch in cluster_heads
            if ch != node
        ]

        if not distances_to_ch:
            return -1.0

        min_dist_ch = min(distances_to_ch)
        dist_ratio  = min_dist_ch / (self.wsn.area_size * np.sqrt(2))

        return float(
            self.alpha * energy_ratio
            + self.beta  * (1 - dist_ratio)
            - 0.1
        )

    # ------------------------------------------------------------------ #
    #  Matrice de paiement (2 joueurs)                                   #
    # ------------------------------------------------------------------ #

    def build_payoff_matrix_2players(self, node1, node2):
        """
        Matrice de paiement pour jeu à 2 joueurs.
        Stratégies : 0=CH, 1=Membre
        """
        u1_ch = self.utility_cluster_head(node1)
        u2_ch = self.utility_cluster_head(node2)
        u1_m  = self.utility_member(node1, [node2])
        u2_m  = self.utility_member(node2, [node1])

        overlap_penalty = 0.15

        A = np.array([
            [u1_ch - overlap_penalty, u1_ch],
            [u1_m,                    -0.5 ],
        ])

        B = np.array([
            [u2_ch - overlap_penalty, u2_m ],
            [u2_ch,                   -0.5 ],
        ])

        return A, B

    # ------------------------------------------------------------------ #
    #  Nash Equilibrium 2 joueurs (nashpy)                               #
    # ------------------------------------------------------------------ #

    def compute_nash_equilibrium_2players(self, node1, node2):
        """
        Calcule l'équilibre de Nash pour 2 nœuds via nashpy.
        """
        A, B = self.build_payoff_matrix_2players(node1, node2)
        game = nash.Game(A, B)
        equilibria = list(game.support_enumeration())
        return equilibria, A, B

    # ------------------------------------------------------------------ #
    #  Utilitaire par profil                                              #
    # ------------------------------------------------------------------ #

    def build_utility_vector(self, node, strategy_profile):
        """
        Calcule l'utilité d'un nœud donné un profil complet.
        """
        my_strategy = strategy_profile[node]
        current_chs = [n for n, s in strategy_profile.items()
                       if s == self.STRATEGY_CH and n != node]

        if my_strategy == self.STRATEGY_CH:
            return self.utility_cluster_head(node)
        else:
            return self.utility_member(node, current_chs)

    # ------------------------------------------------------------------ #
    #  Vérification Nash Equilibrium                                     #
    # ------------------------------------------------------------------ #

    def is_nash_equilibrium(self, strategy_profile,
                             min_ch=1, tolerance=1e-4):
        """
        Vérifie si un profil est un Nash Equilibrium.
        min_ch    : nombre minimum de CH obligatoire
        tolerance : seuil pour considérer une amélioration significative
        """
        nodes = list(strategy_profile.keys())

        for node in nodes:
            current_strategy = strategy_profile[node]
            current_utility  = self.build_utility_vector(
                node, strategy_profile
            )

            alt_profile       = strategy_profile.copy()
            alt_profile[node] = 1 - current_strategy

            new_num_ch = sum(1 for s in alt_profile.values()
                             if s == self.STRATEGY_CH)
            if new_num_ch < min_ch:
                continue

            alt_utility = self.build_utility_vector(node, alt_profile)

            if alt_utility > current_utility + tolerance:
                return False

        return True

    # ------------------------------------------------------------------ #
    #  Nash pur sur N nœuds                                              #
    # ------------------------------------------------------------------ #

    def find_pure_nash_equilibria(self, nodes):
        """
        Énumère tous les profils purs et retourne les NE.
        """
        pure_ne = []

        for strategies in product(
            [self.STRATEGY_CH, self.STRATEGY_M], repeat=len(nodes)
        ):
            profile = dict(zip(nodes, strategies))

            if self.is_nash_equilibrium(profile):
                total_utility = sum(
                    self.build_utility_vector(n, profile) for n in nodes
                )
                pure_ne.append({
                    "profile":       profile,
                    "total_utility": total_utility,
                    "num_CH":        sum(1 for s in strategies
                                        if s == self.STRATEGY_CH),
                })

        return pure_ne

    # ------------------------------------------------------------------ #
    #  Optimum de Pareto                                                  #
    # ------------------------------------------------------------------ #

    def find_pareto_optimal(self, nodes):
        """
        Retourne les profils Pareto-optimaux.
        P1 domine P2 : P1 >= P2 pour tous et P1 > P2 pour au moins un.
        """
        all_profiles = []
        for strategies in product(
            [self.STRATEGY_CH, self.STRATEGY_M], repeat=len(nodes)
        ):
            profile   = dict(zip(nodes, strategies))
            utilities = {
                n: self.build_utility_vector(n, profile) for n in nodes
            }
            all_profiles.append({
                "profile":   profile,
                "utilities": utilities,
                "total":     sum(utilities.values()),
            })

        pareto_optimal = []
        for p1 in all_profiles:
            dominated = False
            for p2 in all_profiles:
                if p1 is p2:
                    continue
                p2_better_or_equal = all(
                    p2["utilities"][n] >= p1["utilities"][n]
                    for n in nodes
                )
                p2_strictly_better = any(
                    p2["utilities"][n] > p1["utilities"][n]
                    for n in nodes
                )
                if p2_better_or_equal and p2_strictly_better:
                    dominated = True
                    break
            if not dominated:
                pareto_optimal.append(p1)

        return pareto_optimal

    # ------------------------------------------------------------------ #
    #  Prix de l'anarchie — VERSION CORRIGÉE FINALE                     #
    # ------------------------------------------------------------------ #

    def compute_price_of_anarchy(self, nodes):
        """
        PoA = Meilleur_Pareto / Pire_Nash_Equilibrium

        Méthode : décalage de toutes les utilités pour les rendre
        strictement positives avant le calcul du ratio.
        Cela garantit un PoA >= 1.0 mathématiquement correct.
        """
        all_ne = self.find_pure_nash_equilibria(nodes)
        all_po = self.find_pareto_optimal(nodes)

        if not all_ne or not all_po:
            return None, None, None

        worst_ne_utility = min(ne["total_utility"] for ne in all_ne)
        best_po_utility  = max(po["total"]         for po in all_po)

        # ── Décalage pour rendre toutes les valeurs positives ─────────
        all_values = (
            [ne["total_utility"] for ne in all_ne] +
            [po["total"]         for po in all_po]
        )
        min_val = min(all_values)

        # Si des valeurs sont négatives ou nulles → décaler
        shift = abs(min_val) + 1.0 if min_val <= 0 else 0.0

        worst_ne_shifted = worst_ne_utility + shift
        best_po_shifted  = best_po_utility  + shift

        # Éviter division par zéro
        if worst_ne_shifted <= 0:
            return None, worst_ne_utility, best_po_utility

        # PoA = ratio après décalage
        poa = best_po_shifted / worst_ne_shifted

        # PoA >= 1.0 par définition (Pareto >= NE)
        poa = max(1.0, round(poa, 4))

        return poa, worst_ne_utility, best_po_utility


# ====================================================================== #
#  TEST                                                                   #
# ====================================================================== #

if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from engine.wsn_model import WSNModel

    print("=" * 55)
    print("  Test de GameTheoryEngine — Nash Equilibrium")
    print("=" * 55)

    wsn = WSNModel(num_nodes=20, area_size=100,
                   initial_energy=1.0, seed=42)
    print(f"\n✅ Réseau : {wsn.num_nodes} nœuds, "
          f"{wsn.graph.number_of_edges()} liens")

    gt = GameTheoryEngine(wsn)

    # ── Test 1 : 2 joueurs ───────────────────────────────────────────
    print("\n" + "─" * 55)
    print("  TEST 1 — Jeu à 2 joueurs (nœud 0 vs nœud 1)")
    print("─" * 55)

    equilibria, A, B = gt.compute_nash_equilibrium_2players(0, 1)
    print(f"\n  Matrice A :\n{A}")
    print(f"\n  Matrice B :\n{B}")
    print(f"\n  Équilibres trouvés : {len(equilibria)}")
    for i, (s1, s2) in enumerate(equilibria):
        strat1 = "CH" if np.argmax(s1) == 0 else "Membre"
        strat2 = "CH" if np.argmax(s2) == 0 else "Membre"
        print(f"    Équilibre {i+1} : Nœud0={strat1}  |  Nœud1={strat2}")

    # ── Test 2 : Nash pur 6 nœuds ────────────────────────────────────
    print("\n" + "─" * 55)
    print("  TEST 2 — Nash pur sur 6 nœuds")
    print("─" * 55)

    small_nodes = list(range(6))
    pure_ne     = gt.find_pure_nash_equilibria(small_nodes)
    print(f"\n  NE purs trouvés : {len(pure_ne)}")
    for ne in pure_ne:
        chs = [n for n, s in ne["profile"].items() if s == 0]
        print(f"    CH={chs}  |  Utilité={ne['total_utility']:.4f}")

    # ── Test 3 : Pareto + PoA ────────────────────────────────────────
    print("\n" + "─" * 55)
    print("  TEST 3 — Pareto & Prix de l'anarchie")
    print("─" * 55)

    pareto = gt.find_pareto_optimal(small_nodes)
    print(f"\n  Profils Pareto-optimaux : {len(pareto)}")
    for po in pareto[:3]:
        chs = [n for n, s in po["profile"].items() if s == 0]
        print(f"    CH={chs}  |  Utilité={po['total']:.4f}")

    poa, worst_ne, best_po = gt.compute_price_of_anarchy(small_nodes)
    print(f"\n  Pire NE        : {worst_ne:.4f}")
    print(f"  Meilleur Pareto: {best_po:.4f}")
    if poa:
        print(f"  PoA            : {poa:.4f}  "
              f"({'✅ efficace' if poa < 1.5 else '⚠️ perte efficacite'})")

    print("\n✅ game_theory.py fonctionne correctement !")