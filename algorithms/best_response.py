import numpy as np
import matplotlib.pyplot as plt
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine.wsn_model import WSNModel
from engine.game_theory import GameTheoryEngine
from algorithms.cluster_formation import ClusterFormation


class BestResponseDynamics:
    """
    Analyse de la convergence des best-response dynamics vers Nash Equilibrium.

    Permet de :
      - Visualiser la trajectoire de convergence
      - Mesurer la vitesse de convergence
      - Comparer différents profils initiaux
      - Analyser la stabilité de l'équilibre
    """

    def __init__(self, wsn_model, game_engine, cluster_formation):
        self.wsn = wsn_model
        self.gt  = game_engine
        self.cf  = cluster_formation

        # Historique complet des runs
        self.all_runs = []

    # ------------------------------------------------------------------ #
    #  Run unique avec traçage complet                                   #
    # ------------------------------------------------------------------ #

    def run_with_trace(self, initial_profile=None, max_iterations=100,
                       verbose=True):
        """
        Exécute les best-response dynamics avec traçage détaillé
        de chaque étape.

        Retourne un dict avec :
          - trajectory    : liste des profils à chaque itération
          - utilities     : utilité totale à chaque itération
          - deviations    : nombre de nœuds ayant dévié à chaque iter
          - converged     : bool
          - iterations    : nombre d'itérations
          - final_profile : profil final
        """
        alive_nodes = self.wsn.get_alive_nodes()

        # Profil initial
        if initial_profile is None:
            self.wsn.reset_roles()
            initial_profile = self.cf._initial_ch_selection(alive_nodes)
            self.cf._assign_members_to_clusters(initial_profile)

        profile    = initial_profile.copy()
        trajectory = [profile.copy()]
        utilities  = [self._total_utility(profile)]
        deviations = [0]
        ch_counts  = [sum(1 for s in profile.values()
                          if s == self.gt.STRATEGY_CH)]

        if verbose:
            print("\n Best-Response Dynamics — Traçage complet")
            print(f"   Profil initial : "
                  f"{sum(1 for s in profile.values() if s == self.gt.STRATEGY_CH)}"
                  f" CH sur {len(alive_nodes)} nœuds")
            print(f"\n   {'Iter':<6} {'CH':>4} {'Utilité':>10} "
                  f"{'Déviations':>12} {'Statut'}")
            print("   " + "─" * 50)

        converged = False

        for iteration in range(1, max_iterations + 1):
            new_profile, n_deviations = self._best_response_step_traced(profile)
            self.cf._assign_members_to_clusters(new_profile)

            num_ch      = sum(1 for s in new_profile.values()
                              if s == self.gt.STRATEGY_CH)
            total_u     = self._total_utility(new_profile)

            trajectory.append(new_profile.copy())
            utilities.append(total_u)
            deviations.append(n_deviations)
            ch_counts.append(num_ch)

            if verbose:
                status = " stable" if n_deviations == 0 else f"🔄 {n_deviations} déviation(s)"
                print(f"   {iteration:<6} {num_ch:>4} {total_u:>10.4f} "
                      f"{n_deviations:>12} {status}")

            if n_deviations == 0:
                converged = True
                if verbose:
                    print(f"\n    Nash Equilibrium atteint à l'itération {iteration}!")
                break

            profile = new_profile

        result = {
            "trajectory":    trajectory,
            "utilities":     utilities,
            "deviations":    deviations,
            "ch_counts":     ch_counts,
            "converged":     converged,
            "iterations":    iteration,
            "final_profile": profile,
        }

        self.all_runs.append(result)
        return result

    # ------------------------------------------------------------------ #
    #  Étape best-response avec comptage des déviations                  #
    # ------------------------------------------------------------------ #

    def _best_response_step_traced(self, profile):
        """
        Une itération de best-response.
        Retourne (nouveau_profil, nombre_de_deviations).
        """
        alive_nodes = list(profile.keys())
        new_profile = profile.copy()
        n_deviations = 0

        n_alive = len(alive_nodes)
        min_ch  = max(1, int(n_alive * self.cf.min_ch_ratio))
        max_ch  = max(1, int(n_alive * self.cf.max_ch_ratio))

        for node in alive_nodes:
            current_strategy = new_profile[node]
            current_chs      = [n for n, s in new_profile.items()
                                 if s == self.gt.STRATEGY_CH and n != node]

            # Utilité actuelle
            if current_strategy == self.gt.STRATEGY_CH:
                u_current = self.gt.utility_cluster_head(node)
            else:
                u_current = self.gt.utility_member(node, current_chs)

            # Contrainte
            num_ch = sum(1 for s in new_profile.values()
                         if s == self.gt.STRATEGY_CH)
            if current_strategy == self.gt.STRATEGY_CH and num_ch <= min_ch:
                continue
            if current_strategy == self.gt.STRATEGY_M and num_ch >= max_ch:
                continue

            # Utilité alternative
            if current_strategy == self.gt.STRATEGY_CH:
                u_alt = self.gt.utility_member(node, current_chs)
            else:
                u_alt = self.gt.utility_cluster_head(node)

            if u_alt > u_current + 1e-4:
                new_profile[node] = 1 - current_strategy
                n_deviations += 1

        return new_profile, n_deviations

    # ------------------------------------------------------------------ #
    #  Analyse multi-runs (robustesse)                                   #
    # ------------------------------------------------------------------ #

    def run_multiple(self, n_runs=10, max_iterations=100, verbose=False):
        """
        Lance n_runs avec des profils initiaux différents.
        Analyse la robustesse et la convergence.

        Retourne les statistiques sur tous les runs.
        """
        print(f"\n Analyse multi-runs ({n_runs} runs)...")
        print(f"   {'Run':<6} {'Convergé':>10} {'Itérations':>12} "
              f"{'CH final':>10} {'Utilité':>10}")
        print("   " + "─" * 55)

        results = []

        for run in range(n_runs):
            # Nouveau profil initial aléatoire
            self.wsn.reset_roles()
            alive_nodes = self.wsn.get_alive_nodes()
            initial     = self.cf._initial_ch_selection(alive_nodes)
            self.cf._assign_members_to_clusters(initial)

            result = self.run_with_trace(
                initial_profile=initial,
                max_iterations=max_iterations,
                verbose=False
            )

            final_u  = result["utilities"][-1]
            final_ch = result["ch_counts"][-1]
            conv     = "✅" if result["converged"] else "⚠️"

            print(f"   {run+1:<6} {conv:>10} {result['iterations']:>12} "
                  f"{final_ch:>10} {final_u:>10.4f}")

            results.append(result)

        # Statistiques globales
        conv_runs  = [r for r in results if r["converged"]]
        iters_list = [r["iterations"] for r in results]
        utils_list = [r["utilities"][-1] for r in results]
        chs_list   = [r["ch_counts"][-1] for r in results]

        stats = {
            "n_runs":             n_runs,
            "convergence_rate":   len(conv_runs) / n_runs,
            "avg_iterations":     np.mean(iters_list),
            "std_iterations":     np.std(iters_list),
            "avg_final_utility":  np.mean(utils_list),
            "std_final_utility":  np.std(utils_list),
            "avg_final_ch":       np.mean(chs_list),
            "std_final_ch":       np.std(chs_list),
        }

        print(f"\n Résumé sur {n_runs} runs :")
        print(f"   Taux de convergence   : {stats['convergence_rate']*100:.1f}%")
        print(f"   Itérations moy.       : {stats['avg_iterations']:.1f} "
              f"± {stats['std_iterations']:.1f}")
        print(f"   Utilité finale moy.   : {stats['avg_final_utility']:.4f} "
              f"± {stats['std_final_utility']:.4f}")
        print(f"   Nombre CH moy.        : {stats['avg_final_ch']:.1f} "
              f"± {stats['std_final_ch']:.1f}")

        return results, stats

    # ------------------------------------------------------------------ #
    #  Analyse de stabilité                                               #
    # ------------------------------------------------------------------ #

    def analyze_stability(self, profile):
        """
        Analyse la stabilité d'un Nash Equilibrium.

        Pour chaque nœud, calcule le "regret" = gain potentiel
        s'il déviait (négatif = stable, positif = instable).

        Retourne un dict {node: regret}.
        """
        alive_nodes = list(profile.keys())
        regrets     = {}

        for node in alive_nodes:
            current_strategy = profile[node]
            current_chs      = [n for n, s in profile.items()
                                 if s == self.gt.STRATEGY_CH and n != node]

            if current_strategy == self.gt.STRATEGY_CH:
                u_current = self.gt.utility_cluster_head(node)
                u_alt     = self.gt.utility_member(node, current_chs)
            else:
                u_current = self.gt.utility_member(node, current_chs)
                u_alt     = self.gt.utility_cluster_head(node)

            # Regret = gain potentiel si déviation
            # Négatif → le nœud est content de sa stratégie actuelle
            regrets[node] = u_alt - u_current

        return regrets

    # ------------------------------------------------------------------ #
    #  Utilitaires                                                        #
    # ------------------------------------------------------------------ #

    def _total_utility(self, profile):
        """Utilité totale du réseau pour un profil donné."""
        chs = [n for n, s in profile.items() if s == self.gt.STRATEGY_CH]
        return sum(
            self.gt.utility_cluster_head(n)
            if profile[n] == self.gt.STRATEGY_CH
            else self.gt.utility_member(n, [c for c in chs if c != n])
            for n in profile
        )

    # ------------------------------------------------------------------ #
    #  Visualisations                                                     #
    # ------------------------------------------------------------------ #

    def visualize_convergence(self, result, title="Convergence Best-Response"):
        """
        Affiche la trajectoire de convergence d'un run :
          - Utilité totale par itération
          - Nombre de déviations par itération
          - Nombre de CH par itération
        """
        fig, axes = plt.subplots(3, 1, figsize=(10, 10), sharex=True)

        iters = list(range(len(result["utilities"])))

        # Utilité totale
        axes[0].plot(iters, result["utilities"], "b-o", markersize=5)
        axes[0].set_ylabel("Utilité totale")
        axes[0].set_title(title)
        axes[0].grid(True, alpha=0.3)
        axes[0].axhline(y=result["utilities"][-1], color="green",
                        linestyle="--", alpha=0.7, label="Équilibre")
        axes[0].legend()

        # Déviations
        axes[1].bar(iters, result["deviations"], color="orange", alpha=0.7)
        axes[1].set_ylabel("Déviations")
        axes[1].set_title("Nombre de nœuds ayant dévié")
        axes[1].grid(True, alpha=0.3)

        # Nombre de CH
        axes[2].plot(iters, result["ch_counts"], "r-s", markersize=5)
        axes[2].set_ylabel("Nombre de CH")
        axes[2].set_xlabel("Itération")
        axes[2].set_title("Évolution du nombre de Cluster Heads")
        axes[2].grid(True, alpha=0.3)

        plt.tight_layout()
        plt.show()
        return fig

    def visualize_stability(self, profile, title="Analyse de stabilité"):
        """
        Affiche le regret de chaque nœud sous forme de barres.
        Barres rouges  = nœud instable (voudrait dévier)
        Barres vertes  = nœud stable   (content de sa stratégie)
        """
        regrets = self.analyze_stability(profile)
        chs     = [n for n, s in profile.items() if s == self.gt.STRATEGY_CH]

        nodes   = sorted(regrets.keys())
        values  = [regrets[n] for n in nodes]
        colors  = ["red" if v > 1e-4 else "green" for v in values]
        labels  = [f"CH{n}" if n in chs else str(n) for n in nodes]

        fig, ax = plt.subplots(figsize=(12, 5))
        bars = ax.bar(labels, values, color=colors, alpha=0.75, edgecolor="black")
        ax.axhline(y=0, color="black", linewidth=1.5)
        ax.axhline(y=1e-4, color="orange", linestyle="--",
                   alpha=0.7, label="Seuil de déviation")
        ax.set_xlabel("Nœud")
        ax.set_ylabel("Regret (gain potentiel si déviation)")
        ax.set_title(title)
        ax.legend()
        ax.grid(True, alpha=0.3, axis="y")

        # Annoter les barres
        for bar, val in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 0.001,
                    f"{val:.3f}", ha="center", va="bottom", fontsize=7)

        plt.tight_layout()
        plt.show()
        return fig

    def visualize_multi_runs(self, results, stats,
                              title="Comparaison multi-runs"):
        """
        Compare les courbes de convergence de tous les runs.
        """
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))

        # Courbes d'utilité
        for i, r in enumerate(results):
            iters = list(range(len(r["utilities"])))
            color = "green" if r["converged"] else "red"
            axes[0].plot(iters, r["utilities"],
                         color=color, alpha=0.5, linewidth=1.5,
                         label=f"Run {i+1}" if i < 5 else "")

        axes[0].set_xlabel("Itération")
        axes[0].set_ylabel("Utilité totale")
        axes[0].set_title("Trajectoires d'utilité (vert=convergé)")
        axes[0].grid(True, alpha=0.3)

        # Distribution des utilités finales
        final_utils = [r["utilities"][-1] for r in results]
        axes[1].hist(final_utils, bins=min(10, len(results)),
                     color="steelblue", edgecolor="black", alpha=0.7)
        axes[1].axvline(x=np.mean(final_utils), color="red",
                        linestyle="--", label=f"Moyenne={np.mean(final_utils):.4f}")
        axes[1].set_xlabel("Utilité finale")
        axes[1].set_ylabel("Fréquence")
        axes[1].set_title("Distribution des utilités finales")
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        plt.suptitle(
            f"{title}\nConvergence: {stats['convergence_rate']*100:.0f}% | "
            f"Iter moy: {stats['avg_iterations']:.1f}",
            fontsize=12, fontweight="bold"
        )
        plt.tight_layout()
        plt.show()
        return fig


# ====================================================================== #
#  TEST                                                                   #
# ====================================================================== #

if __name__ == "__main__":
    print("=" * 55)
    print("  Test — BestResponseDynamics")
    print("=" * 55)

    # 1. Créer le réseau
    wsn = WSNModel(num_nodes=20, area_size=100, initial_energy=1.0, seed=42)
    gt  = GameTheoryEngine(wsn)
    cf  = ClusterFormation(wsn, gt, max_ch_ratio=0.20, min_ch_ratio=0.15)
    brd = BestResponseDynamics(wsn, gt, cf)

    # ── Test 1 : run unique avec traçage ─────────────────────────────
    print("\n" + "─" * 55)
    print("  TEST 1 — Run unique avec traçage")
    print("─" * 55)

    wsn.reset_network()
    result = brd.run_with_trace(max_iterations=50, verbose=True)

    print(f"\n  Résumé du run :")
    print(f"    Convergé      : {' OUI' if result['converged'] else ' NON'}")
    print(f"    Itérations    : {result['iterations']}")
    print(f"    CH final      : {result['ch_counts'][-1]}")
    print(f"    Utilité init  : {result['utilities'][0]:.4f}")
    print(f"    Utilité finale: {result['utilities'][-1]:.4f}")
    gain = result['utilities'][-1] - result['utilities'][0]
    print(f"    Gain total    : {gain:+.4f}")

    # ── Test 2 : Analyse de stabilité ────────────────────────────────
    print("\n" + "─" * 55)
    print("  TEST 2 — Analyse de stabilité du NE")
    print("─" * 55)

    regrets = brd.analyze_stability(result["final_profile"])
    stable  = sum(1 for v in regrets.values() if v <= 1e-4)
    print(f"\n  Nœuds stables (regret ≤ 0) : {stable} / {len(regrets)}")

    top3_unstable = sorted(regrets.items(), key=lambda x: x[1], reverse=True)[:3]
    print(f"  Nœuds les plus 'tentés' de dévier :")
    for node, regret in top3_unstable:
        role = "CH" if result["final_profile"].get(node) == 0 else "M"
        print(f"    Nœud {node:>2} ({role}) → regret={regret:+.4f}")

    # ── Test 3 : Multi-runs ──────────────────────────────────────────
    print("\n" + "─" * 55)
    print("  TEST 3 — Analyse multi-runs (10 runs)")
    print("─" * 55)

    wsn.reset_network()
    results, stats = brd.run_multiple(n_runs=10, max_iterations=50)

    # ── Visualisations ───────────────────────────────────────────────
    print("\n Affichage des graphiques...")

    brd.visualize_convergence(result,
        title="Convergence Best-Response — Run 1")

    brd.visualize_stability(result["final_profile"],
        title="Stabilité du Nash Equilibrium")

    brd.visualize_multi_runs(results, stats,
        title="Analyse multi-runs — Best-Response Dynamics")

    print("\n best_response.py fonctionne correctement !")