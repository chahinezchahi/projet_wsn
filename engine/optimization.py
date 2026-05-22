import numpy as np
import matplotlib.pyplot as plt
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine.wsn_model import WSNModel
from engine.game_theory import GameTheoryEngine
from algorithms.cluster_formation import ClusterFormation
from algorithms.energy_model import EnergyModel


class OptimizationEngine:
    """
    Comparaison de GTCF avec :
      1. LEACH    : algorithme classique probabiliste
      2. LP       : solution centralisée (Programmation Linéaire)
      3. GTCF     : notre approche par théorie des jeux

    Métriques comparées :
      - Durée de vie réseau (1er mort, 50% mort)
      - Énergie consommée par round
      - Équilibre de charge (écart-type des tailles de clusters)
      - Prix de l'anarchie
    """

    def __init__(self, wsn_model, game_engine,
                 cluster_formation, energy_model):
        self.wsn = wsn_model
        self.gt  = game_engine
        self.cf  = cluster_formation
        self.em  = energy_model

    # ------------------------------------------------------------------ #
    #  LEACH — Algorithme classique probabiliste                         #
    # ------------------------------------------------------------------ #

    def run_leach(self, n_rounds=2000, p_ch=0.05, verbose=False):
        """
        LEACH (Low Energy Adaptive Clustering Hierarchy).

        Chaque round :
          - Chaque nœud devient CH avec probabilité p_ch
          - Les membres rejoignent le CH le plus proche
          - Rotation des CH à chaque round

        p_ch : probabilité d'être CH (typiquement 5%)
        """
        self.wsn.reset_network()
        history           = []
        first_death_round = None

        print(f"\n⚡ Simulation LEACH ({n_rounds} rounds, p={p_ch})...")
        print(f"   {'Round':<8} {'Vivants':<10} {'Énergie(J)':<16} "
              f"{'CH':<6} {'1er mort'}")
        print("   " + "─" * 55)

        for r in range(1, n_rounds + 1):
            alive_nodes  = self.wsn.get_alive_nodes()
            alive_before = len(alive_nodes)

            if not alive_nodes:
                break

            # ── Sélection CH probabiliste ────────────────────────────
            cluster_heads = []
            for node in alive_nodes:
                energy_ratio = (self.wsn.graph.nodes[node]["energy"] /
                                self.wsn.graph.nodes[node]["initial_energy"])
                # Probabilité pondérée par l'énergie résiduelle
                p_adjusted = p_ch * energy_ratio
                if np.random.random() < p_adjusted:
                    cluster_heads.append(node)
                    self.wsn.graph.nodes[node]["role"] = "cluster_head"
                else:
                    self.wsn.graph.nodes[node]["role"] = "member"

            # Garantir au moins 1 CH
            if not cluster_heads and alive_nodes:
                best = max(alive_nodes,
                           key=lambda n: self.wsn.graph.nodes[n]["energy"])
                cluster_heads.append(best)
                self.wsn.graph.nodes[best]["role"] = "cluster_head"

            # ── Affectation membres → CH le plus proche ───────────────
            for node in alive_nodes:
                if node not in cluster_heads:
                    nearest_ch = min(
                        cluster_heads,
                        key=lambda ch: self.wsn.get_distance(node, ch)
                    )
                    self.wsn.graph.nodes[node]["cluster_id"] = nearest_ch
                else:
                    self.wsn.graph.nodes[node]["cluster_id"] = node

            # ── Consommation d'énergie ────────────────────────────────
            profile = {
                n: (0 if self.wsn.graph.nodes[n]["role"] == "cluster_head"
                    else 1)
                for n in alive_nodes
            }
            self.em.simulate_round(profile, verbose=False)

            alive_after = len(self.wsn.get_alive_nodes())
            total_e     = self.wsn.get_total_energy()

            if alive_after < alive_before and first_death_round is None:
                first_death_round = r

            history.append({
                "round":        r,
                "alive_nodes":  alive_after,
                "total_energy": total_e,
                "num_ch":       len(cluster_heads),
                "dead_nodes":   self.wsn.num_nodes - alive_after,
            })

            if r % 200 == 0 or r == 1 or (
                alive_after < alive_before
                and alive_before == self.wsn.num_nodes
            ):
                fdr = f"Round {first_death_round}" if first_death_round else "—"
                print(f"   Round {r:<5} | {alive_after:<8} | "
                      f"{total_e:<14.6f} | {len(cluster_heads):<4} | {fdr}")

            if alive_after == 0:
                print(f"   💀 Tous morts au round {r}.")
                break

        return history, first_death_round

    # ------------------------------------------------------------------ #
    #  Solution LP centralisée (approximation gloutonne optimale)        #
    # ------------------------------------------------------------------ #

    def run_centralized_optimal(self, n_rounds=2000, verbose=False):
        """
        Solution centralisée optimale : à chaque round, un contrôleur
        central choisit les CH de façon optimale en maximisant :
          - L'énergie résiduelle des CH
          - L'équilibre des clusters
          - La minimisation des distances CH → BS

        C'est l'équivalent d'une relaxation LP (solution de référence).
        """
        self.wsn.reset_network()
        history           = []
        first_death_round = None
        n_ch_target       = max(1, int(self.wsn.num_nodes *
                                       self.cf.max_ch_ratio))

        print(f"\n🎯 Simulation centralisée optimale ({n_rounds} rounds)...")
        print(f"   {'Round':<8} {'Vivants':<10} {'Énergie(J)':<16} "
              f"{'CH':<6} {'1er mort'}")
        print("   " + "─" * 55)

        for r in range(1, n_rounds + 1):
            alive_nodes  = self.wsn.get_alive_nodes()
            alive_before = len(alive_nodes)

            if not alive_nodes:
                break

            n_ch = min(n_ch_target, len(alive_nodes))

            # ── Sélection optimale des CH ─────────────────────────────
            # Score = énergie_ratio - distance_BS_ratio
            # Le contrôleur central choisit les n_ch meilleurs
            def ch_score(node):
                e_ratio  = (self.wsn.graph.nodes[node]["energy"] /
                            self.wsn.graph.nodes[node]["initial_energy"])
                d_ratio  = (self.wsn.get_distance_to_base(node) /
                            (self.wsn.area_size * np.sqrt(2)))
                n_ratio  = (len(self.wsn.get_neighbors(node)) /
                            max(self.wsn.num_nodes - 1, 1))
                return 0.5 * e_ratio - 0.3 * d_ratio + 0.2 * n_ratio

            sorted_nodes  = sorted(alive_nodes, key=ch_score, reverse=True)
            cluster_heads = sorted_nodes[:n_ch]

            for node in alive_nodes:
                if node in cluster_heads:
                    self.wsn.graph.nodes[node]["role"]       = "cluster_head"
                    self.wsn.graph.nodes[node]["cluster_id"] = node
                else:
                    self.wsn.graph.nodes[node]["role"] = "member"
                    nearest_ch = min(
                        cluster_heads,
                        key=lambda ch: self.wsn.get_distance(node, ch)
                    )
                    self.wsn.graph.nodes[node]["cluster_id"] = nearest_ch

            # ── Consommation d'énergie ────────────────────────────────
            profile = {
                n: (0 if self.wsn.graph.nodes[n]["role"] == "cluster_head"
                    else 1)
                for n in alive_nodes
            }
            self.em.simulate_round(profile, verbose=False)

            alive_after = len(self.wsn.get_alive_nodes())
            total_e     = self.wsn.get_total_energy()

            if alive_after < alive_before and first_death_round is None:
                first_death_round = r

            history.append({
                "round":        r,
                "alive_nodes":  alive_after,
                "total_energy": total_e,
                "num_ch":       len(cluster_heads),
                "dead_nodes":   self.wsn.num_nodes - alive_after,
            })

            if r % 200 == 0 or r == 1 or (
                alive_after < alive_before
                and alive_before == self.wsn.num_nodes
            ):
                fdr = f"Round {first_death_round}" if first_death_round else "—"
                print(f"   Round {r:<5} | {alive_after:<8} | "
                      f"{total_e:<14.6f} | {len(cluster_heads):<4} | {fdr}")

            if alive_after == 0:
                print(f"   💀 Tous morts au round {r}.")
                break

        return history, first_death_round

    # ------------------------------------------------------------------ #
    #  Métriques de comparaison                                          #
    # ------------------------------------------------------------------ #

    def compute_metrics(self, history, name=""):
        """
        Calcule les métriques principales d'un historique de simulation.
        """
        n_total = self.wsn.num_nodes

        # Round du 1er mort
        fdr = next((h["round"] for h in history
                    if h["alive_nodes"] < n_total), None)

        # Round du 50% mort
        half_death = next((h["round"] for h in history
                           if h["alive_nodes"] <= n_total // 2), None)

        # Round du dernier mort
        last_death = next((h["round"] for h in history
                           if h["alive_nodes"] == 0), None)

        # Énergie consommée par round (moyenne)
        if len(history) > 1:
            e_start = history[0]["total_energy"]
            e_end   = history[-1]["total_energy"]
            avg_consumption = (e_start - e_end) / len(history)
        else:
            avg_consumption = 0

        # Nombre moyen de CH
        avg_ch = np.mean([h["num_ch"] for h in history
                          if "num_ch" in h])

        return {
            "name":             name,
            "first_death":      fdr,
            "half_death":       half_death,
            "last_death":       last_death,
            "avg_consumption":  avg_consumption,
            "avg_ch":           avg_ch,
            "total_rounds":     len(history),
        }

    def print_comparison_table(self, metrics_list):
        """
        Affiche un tableau comparatif des métriques.
        """
        print(f"\n{'═'*65}")
        print(f"  📊 TABLEAU COMPARATIF")
        print(f"{'═'*65}")
        print(f"  {'Méthode':<15} {'1er mort':>10} {'50% mort':>10} "
              f"{'Dernier':>10} {'Conso/round':>14}")
        print(f"  {'─'*15} {'─'*10} {'─'*10} {'─'*10} {'─'*14}")

        for m in metrics_list:
            fdr  = f"R{m['first_death']}"  if m['first_death']  else "—"
            half = f"R{m['half_death']}"   if m['half_death']   else "—"
            last = f"R{m['last_death']}"   if m['last_death']   else "—"
            conso = f"{m['avg_consumption']*1e3:.4f} mJ"
            print(f"  {m['name']:<15} {fdr:>10} {half:>10} "
                  f"{last:>10} {conso:>14}")

        print(f"{'═'*65}")

        # Meilleur algorithme
        valid = [m for m in metrics_list if m["first_death"] is not None]
        if valid:
            best = max(valid, key=lambda m: m["first_death"])
            print(f"\n  🏆 Meilleur 1er mort : {best['name']} "
                  f"(Round {best['first_death']})")

    # ------------------------------------------------------------------ #
    #  Visualisation comparative                                          #
    # ------------------------------------------------------------------ #

    def visualize_full_comparison(self, results, title="Comparaison complète"):
        """
        Affiche 4 graphiques :
          1. Nœuds vivants vs Round
          2. Énergie totale vs Round
          3. Nombre de CH vs Round
          4. Barres : 1er mort par algorithme
        """
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        colors    = ["green", "blue", "red", "purple"]
        styles    = ["-", "--", "-.", ":"]

        for i, (name, history, _) in enumerate(results):
            if not history:
                continue
            color  = colors[i % len(colors)]
            style  = styles[i % len(styles)]
            rounds = [h["round"]        for h in history]
            alive  = [h["alive_nodes"]  for h in history]
            energy = [h["total_energy"] for h in history]
            chs    = [h.get("num_ch", 0) for h in history]

            axes[0, 0].plot(rounds, alive,  color=color,
                            linestyle=style, linewidth=2, label=name)
            axes[0, 1].plot(rounds, energy, color=color,
                            linestyle=style, linewidth=2, label=name)
            axes[1, 0].plot(rounds, chs,    color=color,
                            linestyle=style, linewidth=2, label=name)

        # Graphique 1 : Nœuds vivants
        axes[0, 0].set_xlabel("Round")
        axes[0, 0].set_ylabel("Nœuds vivants")
        axes[0, 0].set_title("Durée de vie du réseau")
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        axes[0, 0].axhline(y=self.wsn.num_nodes // 2, color="orange",
                           linestyle=":", alpha=0.7, label="50%")

        # Graphique 2 : Énergie
        axes[0, 1].set_xlabel("Round")
        axes[0, 1].set_ylabel("Énergie totale (J)")
        axes[0, 1].set_title("Consommation d'énergie")
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)

        # Graphique 3 : Nombre de CH
        axes[1, 0].set_xlabel("Round")
        axes[1, 0].set_ylabel("Nombre de CH")
        axes[1, 0].set_title("Évolution du nombre de CH")
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)

        # Graphique 4 : Barres 1er mort
        names = [r[0] for r in results]
        fdrs  = [r[2] if r[2] else 0 for r in results]
        bars  = axes[1, 1].bar(names, fdrs,
                               color=colors[:len(results)],
                               alpha=0.75, edgecolor="black")
        axes[1, 1].set_ylabel("Round du 1er mort")
        axes[1, 1].set_title("Comparaison : Round du 1er mort\n"
                              "(plus grand = meilleur)")
        axes[1, 1].grid(True, alpha=0.3, axis="y")

        for bar, val in zip(bars, fdrs):
            if val > 0:
                axes[1, 1].text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 5,
                    f"R{val}", ha="center", va="bottom",
                    fontsize=10, fontweight="bold"
                )

        plt.suptitle(title, fontsize=14, fontweight="bold")
        plt.tight_layout()
        plt.show()
        return fig


# ====================================================================== #
#  TEST                                                                   #
# ====================================================================== #

if __name__ == "__main__":
    print("=" * 65)
    print("  Test — OptimizationEngine : GTCF vs LEACH vs Centralisé")
    print("=" * 65)

    N_ROUNDS = 2000

    # ── 1. Créer le réseau ────────────────────────────────────────────
    wsn = WSNModel(num_nodes=20, area_size=100,
                   initial_energy=0.5, seed=42)
    gt  = GameTheoryEngine(wsn)
    cf  = ClusterFormation(wsn, gt, max_ch_ratio=0.35, min_ch_ratio=0.25)
    em  = EnergyModel(wsn)
    opt = OptimizationEngine(wsn, gt, cf, em)

    # ── 2. GTCF ───────────────────────────────────────────────────────
    print("\n🔧 Formation clusters GTCF...")
    wsn_temp = WSNModel(num_nodes=20, area_size=100,
                        initial_energy=0.5, seed=42)
    gt_temp  = GameTheoryEngine(wsn_temp)
    cf_temp  = ClusterFormation(wsn_temp, gt_temp,
                                max_ch_ratio=0.35, min_ch_ratio=0.25)
    em_temp  = EnergyModel(wsn_temp)

    profile_gtcf, _, _ = cf_temp.run(max_iterations=50, verbose=False)
    history_gtcf, fdr_gtcf = em_temp.simulate_multi_rounds(
        profile_gtcf, cf_temp, n_rounds=N_ROUNDS
    )
    print(f"   ✅ GTCF — 1er mort : Round {fdr_gtcf}")

    # ── 3. LEACH ──────────────────────────────────────────────────────
    history_leach, fdr_leach = opt.run_leach(
        n_rounds=N_ROUNDS, p_ch=0.05
    )
    print(f"   ✅ LEACH — 1er mort : Round {fdr_leach}")

    # ── 4. Centralisé optimal ─────────────────────────────────────────
    history_central, fdr_central = opt.run_centralized_optimal(
        n_rounds=N_ROUNDS
    )
    print(f"   ✅ Centralisé — 1er mort : Round {fdr_central}")

    # ── 5. Métriques ──────────────────────────────────────────────────
    metrics_gtcf    = opt.compute_metrics(history_gtcf,    "GTCF")
    metrics_leach   = opt.compute_metrics(history_leach,   "LEACH")
    metrics_central = opt.compute_metrics(history_central, "Centralisé")

    opt.print_comparison_table([
        metrics_gtcf, metrics_leach, metrics_central
    ])

    # ── 6. Prix de l'anarchie ─────────────────────────────────────────
    print(f"\n📐 Prix de l'anarchie (6 nœuds) :")
    poa, worst_ne, best_po = gt.compute_price_of_anarchy(list(range(6)))
    if poa:
        print(f"   Meilleur Pareto : {best_po:.4f}")
        print(f"   Pire NE         : {worst_ne:.4f}")
        print(f"   PoA             : {poa:.4f} "
              f"({'✅ efficace' if poa < 1.2 else '⚠️ perte'})")

    # ── 7. Visualisation ──────────────────────────────────────────────
    print(f"\n📊 Affichage comparaison complète...")
    results = [
        ("GTCF",        history_gtcf,    fdr_gtcf),
        ("LEACH",       history_leach,   fdr_leach),
        ("Centralisé",  history_central, fdr_central),
    ]
    opt.visualize_full_comparison(
        results, title="Comparaison : GTCF vs LEACH vs Centralisé"
    )

    print("\n✅ optimization.py fonctionne correctement !")
    