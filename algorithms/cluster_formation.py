import numpy as np
import random
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine.wsn_model import WSNModel
from engine.game_theory import GameTheoryEngine


class ClusterFormation:
    """
    Formation de clusters dans un WSN par théorie des jeux.
    Approche best-response itérative → convergence Nash Equilibrium.
    Inspiré de GTIACO (Telecom. Systems 2024).
    """

    def __init__(self, wsn_model, game_engine,
                 max_ch_ratio=0.20, min_ch_ratio=0.15):
        self.wsn          = wsn_model
        self.gt           = game_engine
        self.max_ch_ratio = max_ch_ratio
        self.min_ch_ratio = min_ch_ratio
        self.history      = []

    # ------------------------------------------------------------------ #
    #  Sélection initiale des CH                                         #
    # ------------------------------------------------------------------ #

    def _initial_ch_selection(self, alive_nodes):
        """
        Sélection initiale pondérée par l'énergie résiduelle.
        """
        n_ch_target = max(1, int(len(alive_nodes) * self.max_ch_ratio))

        energies = np.array([
            self.wsn.graph.nodes[n]["energy"] for n in alive_nodes
        ])
        total_energy = energies.sum()

        probs = (energies / total_energy
                 if total_energy > 0
                 else np.ones(len(alive_nodes)) / len(alive_nodes))

        chosen_ch = np.random.choice(
            alive_nodes, size=n_ch_target, replace=False, p=probs
        )

        return {
            n: (self.gt.STRATEGY_CH if n in chosen_ch else self.gt.STRATEGY_M)
            for n in alive_nodes
        }

    # ------------------------------------------------------------------ #
    #  Affectation membres → CH                                          #
    # ------------------------------------------------------------------ #

    def _assign_members_to_clusters(self, profile):
        """
        Chaque membre rejoint le CH le plus proche
        (voisin en priorité, sinon réseau complet).
        """
        cluster_heads = [n for n, s in profile.items()
                         if s == self.gt.STRATEGY_CH]

        if not cluster_heads:
            return

        for n in profile:
            self.wsn.graph.nodes[n]["cluster_id"] = None
            if profile[n] == self.gt.STRATEGY_CH:
                self.wsn.graph.nodes[n]["cluster_id"] = n

        for node, strategy in profile.items():
            if strategy == self.gt.STRATEGY_M:
                neighbors    = self.wsn.get_neighbors(node)
                ch_neighbors = [n for n in neighbors if n in cluster_heads]

                nearest_ch = min(
                    ch_neighbors if ch_neighbors else cluster_heads,
                    key=lambda ch: self.wsn.get_distance(node, ch)
                )
                self.wsn.graph.nodes[node]["cluster_id"] = nearest_ch

    # ------------------------------------------------------------------ #
    #  Best-response update — VERSION CORRIGÉE                           #
    # ------------------------------------------------------------------ #

    def _best_response_update(self, profile):
        """
        Chaque nœud recalcule sa meilleure réponse.
        Respecte les contraintes min/max CH.
        Retourne (nouveau_profil, changed).
        """
        alive_nodes = list(profile.keys())
        new_profile = profile.copy()
        changed     = False

        random.shuffle(alive_nodes)

        n_alive = len(alive_nodes)
        min_ch  = max(1, int(n_alive * self.min_ch_ratio))
        max_ch  = max(1, int(n_alive * self.max_ch_ratio))

        for node in alive_nodes:
            current_strategy = new_profile[node]
            current_chs      = [n for n, s in new_profile.items()
                                 if s == self.gt.STRATEGY_CH and n != node]

            # Utilité actuelle
            if current_strategy == self.gt.STRATEGY_CH:
                u_current = self.gt.utility_cluster_head(node)
            else:
                u_current = self.gt.utility_member(node, current_chs)

            # Vérifier la contrainte avant de changer
            num_ch = sum(1 for s in new_profile.values()
                         if s == self.gt.STRATEGY_CH)

            # Si CH veut devenir membre → vérifier min_ch
            if current_strategy == self.gt.STRATEGY_CH and num_ch <= min_ch:
                continue   # interdit : déjà au minimum

            # Si membre veut devenir CH → vérifier max_ch
            if current_strategy == self.gt.STRATEGY_M and num_ch >= max_ch:
                continue   # interdit : déjà au maximum

            # Utilité alternative
            if current_strategy == self.gt.STRATEGY_CH:
                u_alt = self.gt.utility_member(node, current_chs)
            else:
                u_alt = self.gt.utility_cluster_head(node)

            if u_alt > u_current + 1e-4:
                new_profile[node] = 1 - current_strategy
                changed = True

        return new_profile, changed

    # ------------------------------------------------------------------ #
    #  Algorithme principal GTCF                                         #
    # ------------------------------------------------------------------ #

    def run(self, max_iterations=50, verbose=True):
        """
        Lance l'algorithme GTCF.
        Retourne (profile, converged, iterations).
        """
        self.history = []
        alive_nodes  = self.wsn.get_alive_nodes()

        if not alive_nodes:
            print(" Aucun nœud vivant.")
            return {}, False, 0

        self.wsn.reset_roles()
        profile = self._initial_ch_selection(alive_nodes)
        self._assign_members_to_clusters(profile)
        self._apply_profile_to_wsn(profile)
        self._record_state(profile, iteration=0)

        if verbose:
            num_ch = sum(1 for s in profile.values()
                         if s == self.gt.STRATEGY_CH)
            print("\n Démarrage GTCF — Game-Theory Cluster Formation")
            print(f"   Nœuds vivants : {len(alive_nodes)}")
            print(f"   CH initiaux   : {num_ch}")

        converged = False

        for iteration in range(1, max_iterations + 1):
            profile, changed = self._best_response_update(profile)
            self._assign_members_to_clusters(profile)
            self._apply_profile_to_wsn(profile)
            self._record_state(profile, iteration)

            num_ch  = sum(1 for s in profile.values()
                          if s == self.gt.STRATEGY_CH)

            if verbose:
                total_u = self.history[-1]["total_utility"]
                print(f"   Iter {iteration:>3} | CH={num_ch:>2} "
                      f"| Utilité={total_u:.4f} "
                      f"| {' stable' if not changed else '🔄 change'}")

            if not changed:
                converged = True
                if verbose:
                    print(f"\n Convergence à l'itération {iteration} "
                          f"→ Nash Equilibrium !")
                break

        if not converged and verbose:
            print(f"\n  Max itérations ({max_iterations}) sans convergence.")

        return profile, converged, iteration

    # ------------------------------------------------------------------ #
    #  Helpers                                                            #
    # ------------------------------------------------------------------ #

    def _apply_profile_to_wsn(self, profile):
        for node, strategy in profile.items():
            self.wsn.graph.nodes[node]["role"] = (
                "cluster_head" if strategy == self.gt.STRATEGY_CH else "member"
            )

    def _record_state(self, profile, iteration):
        alive_nodes = list(profile.keys())
        chs         = [n for n, s in profile.items()
                       if s == self.gt.STRATEGY_CH]
        total_utility = sum(
            self.gt.utility_cluster_head(n)
            if profile[n] == self.gt.STRATEGY_CH
            else self.gt.utility_member(n, [c for c in chs if c != n])
            for n in alive_nodes
        )
        self.history.append({
            "iteration":     iteration,
            "num_ch":        len(chs),
            "cluster_heads": chs.copy(),
            "total_utility": total_utility,
        })

    # ------------------------------------------------------------------ #
    #  Statistiques clusters                                              #
    # ------------------------------------------------------------------ #

    def get_cluster_stats(self, profile):
        chs = [n for n, s in profile.items() if s == self.gt.STRATEGY_CH]
        if not chs:
            return {}

        cluster_sizes = {
            ch: len([n for n in profile
                     if self.wsn.graph.nodes[n]["cluster_id"] == ch])
            for ch in chs
        }

        avg_dist_to_ch = [
            self.wsn.get_distance(node,
                                  self.wsn.graph.nodes[node]["cluster_id"])
            for node, strategy in profile.items()
            if strategy == self.gt.STRATEGY_M
            and self.wsn.graph.nodes[node]["cluster_id"] is not None
        ]

        return {
            "num_clusters":     len(chs),
            "cluster_heads":    chs,
            "cluster_sizes":    cluster_sizes,
            "avg_cluster_size": np.mean(list(cluster_sizes.values())),
            "max_cluster_size": max(cluster_sizes.values()),
            "min_cluster_size": min(cluster_sizes.values()),
            "avg_dist_to_ch":   np.mean(avg_dist_to_ch) if avg_dist_to_ch else 0,
            "load_balance":     np.std(list(cluster_sizes.values())),
        }

    # ------------------------------------------------------------------ #
    #  Visualisation                                                      #
    # ------------------------------------------------------------------ #

    def visualize_clusters(self, profile, title="Formation de clusters — GTCF"):
        fig, axes = plt.subplots(1, 2, figsize=(16, 7))

        ax   = axes[0]
        chs  = [n for n, s in profile.items() if s == self.gt.STRATEGY_CH]
        colors      = plt.cm.Set1(np.linspace(0, 1, max(len(chs), 1)))
        ch_color_map = {ch: colors[i] for i, ch in enumerate(chs)}

        for node, strategy in profile.items():
            x, y  = self.wsn.graph.nodes[node]["pos"]
            ch_id = self.wsn.graph.nodes[node]["cluster_id"]
            color = ch_color_map.get(ch_id, (0.5, 0.5, 0.5, 1.0))

            if strategy == self.gt.STRATEGY_CH:
                ax.plot(x, y, "s", color=color, markersize=14,
                        markeredgecolor="black", markeredgewidth=1.5, zorder=3)
                ax.annotate(f"CH{node}", (x, y),
                            xytext=(3, 3), textcoords="offset points",
                            fontsize=7, fontweight="bold")
            else:
                ax.plot(x, y, "o", color=color, markersize=8,
                        markeredgecolor="gray", markeredgewidth=0.5, zorder=2)
                ax.annotate(str(node), (x, y),
                            xytext=(2, 2), textcoords="offset points", fontsize=6)

                if ch_id is not None:
                    ch_x, ch_y = self.wsn.graph.nodes[ch_id]["pos"]
                    ax.plot([x, ch_x], [y, ch_y], "-",
                            color=color, alpha=0.4, linewidth=1, zorder=1)

        ax.plot(*self.wsn.base_station, "*", color="blue",
                markersize=18, zorder=5, label="Station de base")

        patches = [mpatches.Patch(color=ch_color_map[ch], label=f"Cluster {ch}")
                   for ch in chs]
        ax.legend(handles=patches, loc="upper right", fontsize=7)
        ax.set_xlim(-5, self.wsn.area_size + 5)
        ax.set_ylim(-5, self.wsn.area_size + 5)
        ax.set_xlabel("X (mètres)")
        ax.set_ylabel("Y (mètres)")
        ax.set_title(title)
        ax.grid(True, alpha=0.3)

        # Courbe de convergence
        ax2    = axes[1]
        iters     = [h["iteration"]     for h in self.history]
        utilities = [h["total_utility"] for h in self.history]
        num_chs   = [h["num_ch"]        for h in self.history]

        ax2.plot(iters, utilities, "b-o", markersize=5, label="Utilité totale")
        ax2.set_xlabel("Itération")
        ax2.set_ylabel("Utilité totale", color="blue")
        ax2.tick_params(axis="y", labelcolor="blue")
        ax2.set_title("Convergence vers Nash Equilibrium")
        ax2.grid(True, alpha=0.3)

        ax3 = ax2.twinx()
        ax3.plot(iters, num_chs, "r--s", markersize=5, label="Nombre de CH")
        ax3.set_ylabel("Nombre de CH", color="red")
        ax3.tick_params(axis="y", labelcolor="red")

        lines1, labels1 = ax2.get_legend_handles_labels()
        lines2, labels2 = ax3.get_legend_handles_labels()
        ax2.legend(lines1 + lines2, labels1 + labels2,
                   loc="lower right", fontsize=8)

        plt.suptitle(title, fontsize=13, fontweight="bold")
        plt.tight_layout()
        plt.show()
        return fig


# ====================================================================== #
#  TEST                                                                   #
# ====================================================================== #

if __name__ == "__main__":
    print("=" * 55)
    print("  Test — ClusterFormation (GTCF)")
    print("=" * 55)

    wsn = WSNModel(num_nodes=20, area_size=100, initial_energy=1.0, seed=42)
    gt  = GameTheoryEngine(wsn)
    cf  = ClusterFormation(wsn, gt, max_ch_ratio=0.20, min_ch_ratio=0.15)

    # Lancer GTCF
    profile, converged, n_iter = cf.run(max_iterations=50, verbose=True)

    # Statistiques
    print("\n Statistiques des clusters :")
    stats = cf.get_cluster_stats(profile)
    for k, v in stats.items():
        print(f"   {k:<22} = {v:.4f}" if isinstance(v, float)
              else f"   {k:<22} = {v}")

    # Vérification NE — VERSION CORRIGÉE
    alive   = wsn.get_alive_nodes()
    n_alive = len(alive)
    min_ch  = max(1, int(n_alive * cf.min_ch_ratio))

    is_ne = gt.is_nash_equilibrium(
        {n: profile[n] for n in alive},
        min_ch=min_ch,
        tolerance=1e-4
    )

    print(f"\n   Nash Equilibrium vérifié : {' OUI' if is_ne else ' NON'}")
    print(f"   Convergence             : {' OUI' if converged else '  NON'}")
    print(f"   Itérations              : {n_iter}")

    # Visualisation
    print("\n  Affichage des clusters...")
    cf.visualize_clusters(profile)

    print("\n cluster_formation.py fonctionne correctement !")