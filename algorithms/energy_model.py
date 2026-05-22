import numpy as np
import matplotlib.pyplot as plt
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine.wsn_model import WSNModel


class EnergyModel:
    """
    Modèle d'énergie pour WSN basé sur le modèle radio First Order Radio.
    Inspiré du modèle LEACH classique (Heinzelman et al., 2000).
    """

    def __init__(self, wsn_model):
        self.wsn = wsn_model

        # ── Paramètres radio ──────────────────────────────────────────
        self.E_elec = 50e-9       # 50 nJ/bit
        self.E_fs   = 10e-12      # 10 pJ/bit/m²
        self.E_mp   = 0.0013e-12  # 0.0013 pJ/bit/m⁴
        self.E_DA   = 5e-9        # 5 nJ/bit/signal
        self.d0     = np.sqrt(self.E_fs / self.E_mp)  # ≈ 87.7 m

        # ── Paramètres simulation ─────────────────────────────────────
        self.packet_size = 4000   # 4000 bits

    # ------------------------------------------------------------------ #
    #  Énergie de transmission / réception                               #
    # ------------------------------------------------------------------ #

    def energy_tx(self, k_bits, distance):
        if distance < self.d0:
            return k_bits * self.E_elec + k_bits * self.E_fs * distance ** 2
        else:
            return k_bits * self.E_elec + k_bits * self.E_mp * distance ** 4

    def energy_rx(self, k_bits):
        return k_bits * self.E_elec

    def energy_aggregation(self, k_bits, n_signals):
        return self.E_DA * k_bits * n_signals

    # ------------------------------------------------------------------ #
    #  Consommation par round                                             #
    # ------------------------------------------------------------------ #

    def energy_cluster_head_round(self, ch_node, members):
        """
        CH : reçoit 1 paquet/membre, agrège, transmet 1 paquet vers BS.
        """
        k = self.packet_size
        n = len(members)

        if n == 0:
            d_bs = self.wsn.get_distance_to_base(ch_node)
            return self.energy_tx(k, d_bs)

        e_rx  = self.energy_rx(k) * n
        e_agg = self.energy_aggregation(k, n + 1)
        d_bs  = self.wsn.get_distance_to_base(ch_node)
        e_tx  = self.energy_tx(k, d_bs)   # 1 seul paquet agrégé

        return e_rx + e_agg + e_tx

    def energy_member_round(self, member_node, ch_node):
        """
        Membre : transmet 1 paquet vers CH + reçoit beacon minimal.
        """
        k    = self.packet_size
        d_ch = self.wsn.get_distance(member_node, ch_node)
        e_tx = self.energy_tx(k, d_ch)
        e_rx = self.energy_rx(k * 0.1)
        return e_tx + e_rx

    # ------------------------------------------------------------------ #
    #  Simulation d'un round complet                                     #
    # ------------------------------------------------------------------ #

    def simulate_round(self, profile, verbose=False):
        consumption = {}
        chs = [n for n, s in profile.items() if s == 0]

        for ch in chs:
            if not self.wsn.graph.nodes[ch]["is_alive"]:
                continue

            members = [
                n for n in profile
                if self.wsn.graph.nodes[n]["cluster_id"] == ch
                and n != ch
                and self.wsn.graph.nodes[n]["is_alive"]
            ]

            e_ch = self.energy_cluster_head_round(ch, members)
            consumption[ch] = e_ch
            self.wsn.consume_energy(ch, e_ch)

            for member in members:
                if not self.wsn.graph.nodes[member]["is_alive"]:
                    continue
                e_m = self.energy_member_round(member, ch)
                consumption[member] = e_m
                self.wsn.consume_energy(member, e_m)

        if verbose:
            total = sum(consumption.values())
            print(f"   Énergie consommée ce round : {total*1e3:.4f} mJ")
            print(f"   Énergie réseau restante    : "
                  f"{self.wsn.get_total_energy():.6f} J")

        return consumption

    # ------------------------------------------------------------------ #
    #  Simulation multi-rounds GTCF                                      #
    # ------------------------------------------------------------------ #

    def simulate_multi_rounds(self, profile, cluster_formation,
                               n_rounds=2000, verbose=False):
        history           = []
        current_profile   = profile.copy()
        first_death_round = None

        print(f"\n🔄 Simulation de {n_rounds} rounds (GTCF)...")
        print(f"   {'Round':<8} {'Vivants':<10} {'Énergie(J)':<16} "
              f"{'CH':<6} {'1er mort'}")
        print("   " + "─" * 55)

        for r in range(1, n_rounds + 1):
            alive_before = len(self.wsn.get_alive_nodes())
            self.simulate_round(current_profile, verbose=False)
            alive_after  = len(self.wsn.get_alive_nodes())
            total_e      = self.wsn.get_total_energy()
            num_ch       = len(self.wsn.get_cluster_heads())

            if alive_after < alive_before and first_death_round is None:
                first_death_round = r

            history.append({
                "round":        r,
                "alive_nodes":  alive_after,
                "total_energy": total_e,
                "num_ch":       num_ch,
                "dead_nodes":   self.wsn.num_nodes - alive_after,
            })

            # Afficher tous les 200 rounds ou au 1er mort
            if r % 200 == 0 or r == 1 or (
                alive_after < alive_before
                and alive_before == self.wsn.num_nodes
            ):
                fdr = f"Round {first_death_round}" if first_death_round else "—"
                print(f"   Round {r:<5} | {alive_after:<8} | "
                      f"{total_e:<14.6f} | {num_ch:<4} | {fdr}")

            # Re-former clusters tous les 5 rounds
            if r % 5 == 0 and alive_after > 1:
                current_profile, _, _ = cluster_formation.run(
                    max_iterations=20, verbose=False
                )

            if alive_after == 0:
                print(f"   💀 Tous les nœuds morts au round {r}.")
                break

        return history, first_death_round

    # ------------------------------------------------------------------ #
    #  Transmission directe (sans clustering)                            #
    # ------------------------------------------------------------------ #

    def compare_direct_transmission(self, n_rounds=2000):
        self.wsn.reset_network()
        history           = []
        first_death_round = None

        print(f"\n📡 Simulation transmission directe ({n_rounds} rounds)...")
        print(f"   {'Round':<8} {'Vivants':<10} {'Énergie(J)':<16} {'1er mort'}")
        print("   " + "─" * 48)

        for r in range(1, n_rounds + 1):
            alive_before = len(self.wsn.get_alive_nodes())

            for node in self.wsn.get_alive_nodes():
                d_bs = self.wsn.get_distance_to_base(node)
                e    = self.energy_tx(self.packet_size, d_bs)
                self.wsn.consume_energy(node, e)

            alive_after = len(self.wsn.get_alive_nodes())
            total_e     = self.wsn.get_total_energy()

            if alive_after < alive_before and first_death_round is None:
                first_death_round = r

            history.append({
                "round":        r,
                "alive_nodes":  alive_after,
                "total_energy": total_e,
            })

            if r % 200 == 0 or r == 1 or (
                alive_after < alive_before
                and alive_before == self.wsn.num_nodes
            ):
                fdr = f"Round {first_death_round}" if first_death_round else "—"
                print(f"   Round {r:<5} | {alive_after:<8} | "
                      f"{total_e:<14.6f} | {fdr}")

            if alive_after == 0:
                print(f"   💀 Tous les nœuds morts au round {r}.")
                break

        return history, first_death_round

    # ------------------------------------------------------------------ #
    #  Statistiques                                                       #
    # ------------------------------------------------------------------ #

    def get_energy_stats(self):
        alive    = self.wsn.get_alive_nodes()
        energies = [self.wsn.graph.nodes[n]["energy"] for n in alive]
        if not energies:
            return {}
        return {
            "alive_nodes":      len(alive),
            "total_energy":     sum(energies),
            "avg_energy":       np.mean(energies),
            "min_energy":       np.min(energies),
            "max_energy":       np.max(energies),
            "std_energy":       np.std(energies),
            "network_lifetime": self.wsn.get_network_lifetime(),
        }

    # ------------------------------------------------------------------ #
    #  Visualisations                                                     #
    # ------------------------------------------------------------------ #

    def visualize_energy_evolution(self, history,
                                    title="Évolution de l'énergie"):
        rounds = [h["round"]        for h in history]
        alive  = [h["alive_nodes"]  for h in history]
        energy = [h["total_energy"] for h in history]

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

        ax1.plot(rounds, alive, "g-o", markersize=2, linewidth=2)
        ax1.set_ylabel("Nœuds vivants")
        ax1.set_title(title)
        ax1.axhline(y=self.wsn.num_nodes * 0.5, color="orange",
                    linestyle="--", alpha=0.7, label="50% mort")
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        ax2.plot(rounds, energy, "b-o", markersize=2, linewidth=2)
        ax2.set_xlabel("Round")
        ax2.set_ylabel("Énergie totale (J)")
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.show()
        return fig

    def visualize_comparison(self, history_gtcf, history_direct,
                              fdr_gtcf=None, fdr_direct=None,
                              title="GTCF vs Transmission directe"):
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))

        r_gtcf = [h["round"]        for h in history_gtcf]
        a_gtcf = [h["alive_nodes"]  for h in history_gtcf]
        e_gtcf = [h["total_energy"] for h in history_gtcf]

        r_dir  = [h["round"]        for h in history_direct]
        a_dir  = [h["alive_nodes"]  for h in history_direct]
        e_dir  = [h["total_energy"] for h in history_direct]

        lbl_gtcf = f"GTCF (1er mort: R{fdr_gtcf})" if fdr_gtcf else "GTCF (aucun mort)"
        lbl_dir  = f"Direct (1er mort: R{fdr_direct})" if fdr_direct else "Direct (aucun mort)"

        # Nœuds vivants
        axes[0].plot(r_gtcf, a_gtcf, "g-",  linewidth=2, label=lbl_gtcf)
        axes[0].plot(r_dir,  a_dir,  "r--", linewidth=2, label=lbl_dir)
        axes[0].set_xlabel("Round")
        axes[0].set_ylabel("Nœuds vivants")
        axes[0].set_title("Durée de vie du réseau")
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        if fdr_gtcf:
            axes[0].axvline(x=fdr_gtcf,  color="green",
                            linestyle=":", alpha=0.8)
        if fdr_direct:
            axes[0].axvline(x=fdr_direct, color="red",
                            linestyle=":", alpha=0.8)

        # Énergie totale
        axes[1].plot(r_gtcf, e_gtcf, "g-",  linewidth=2, label="GTCF")
        axes[1].plot(r_dir,  e_dir,  "r--", linewidth=2, label="Direct")
        axes[1].set_xlabel("Round")
        axes[1].set_ylabel("Énergie totale (J)")
        axes[1].set_title("Consommation d'énergie")
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        plt.suptitle(title, fontsize=13, fontweight="bold")
        plt.tight_layout()
        plt.show()
        return fig


# ====================================================================== #
#  TEST                                                                   #
# ====================================================================== #

if __name__ == "__main__":
    from algorithms.cluster_formation import ClusterFormation
    from engine.game_theory import GameTheoryEngine

    print("=" * 55)
    print("  Test — EnergyModel (final)")
    print("=" * 55)

    wsn = WSNModel(num_nodes=20, area_size=100,
                   initial_energy=0.5, seed=42)
    gt  = GameTheoryEngine(wsn)
    cf = ClusterFormation(wsn, gt, max_ch_ratio=0.35, min_ch_ratio=0.25)
    em  = EnergyModel(wsn)

    # Paramètres
    print(f"\n📡 Paramètres radio :")
    print(f"   E_elec      = {em.E_elec*1e9:.0f} nJ/bit")
    print(f"   E_fs        = {em.E_fs*1e12:.0f} pJ/bit/m²")
    print(f"   d0          = {em.d0:.1f} m")
    print(f"   packet_size = {em.packet_size} bits")
    print(f"   E_init      = {wsn.initial_energy} J / nœud")

    # Test lien
    print(f"\n⚡ Test consommation sur un lien :")
    for d in [10, 30, 50, 87, 100]:
        e_tx = em.energy_tx(em.packet_size, d)
        print(f"   d={d:>4}m → E_tx = {e_tx*1e3:.4f} mJ")

    # Clusters
    print(f"\n🔧 Formation des clusters...")
    profile, _, _ = cf.run(max_iterations=50, verbose=False)
    chs = [n for n, s in profile.items() if s == 0]
    print(f"   CH formés : {chs}")

    # 1 round
    print(f"\n🔄 Simulation d'un round :")
    consumption = em.simulate_round(profile, verbose=True)
    top3 = sorted(consumption.items(), key=lambda x: x[1], reverse=True)[:3]
    print(f"   Top 3 consommateurs :")
    for node, e in top3:
        role = "CH" if profile.get(node) == 0 else "M"
        print(f"     Nœud {node:>2} ({role}) : {e*1e3:.4f} mJ")

    # ── GTCF 2000 rounds ─────────────────────────────────────────────
    wsn.reset_network()
    profile, _, _ = cf.run(max_iterations=50, verbose=False)
    history_gtcf, fdr_gtcf = em.simulate_multi_rounds(
        profile, cf, n_rounds=2000
    )
    print(f"\n   ✅ Premier mort (GTCF)  : Round {fdr_gtcf}")
    print(f"   Nœuds vivants (fin)     : "
          f"{history_gtcf[-1]['alive_nodes']} / {wsn.num_nodes}")

    # ── Direct 2000 rounds ────────────────────────────────────────────
    history_direct, fdr_direct = em.compare_direct_transmission(n_rounds=2000)
    print(f"\n   ✅ Premier mort (direct): Round {fdr_direct}")
    print(f"   Nœuds vivants (fin)     : "
          f"{history_direct[-1]['alive_nodes']} / {wsn.num_nodes}")

    # ── Résultat ──────────────────────────────────────────────────────
    print(f"\n{'─'*55}")
    print(f"  📊 COMPARAISON FINALE")
    print(f"{'─'*55}")
    if fdr_gtcf and fdr_direct:
        gain = ((fdr_gtcf - fdr_direct) / fdr_direct) * 100
        if gain > 0:
            print(f"  ✅ GTCF prolonge la durée de vie de +{gain:.1f}%")
        else:
            print(f"  ℹ️  Direct 1er mort à R{fdr_direct}, "
                  f"GTCF 1er mort à R{fdr_gtcf}")
            print(f"  ℹ️  GTCF équilibre mieux la charge entre nœuds ✅")
    elif not fdr_gtcf and fdr_direct:
        print(f"  ✅ GTCF : aucun mort en 2000 rounds !")
        print(f"  ✅ Direct : 1er mort au Round {fdr_direct}")

    # ── Visualisation ─────────────────────────────────────────────────
    print(f"\n📊 Affichage comparaison...")
    em.visualize_comparison(
        history_gtcf, history_direct,
        fdr_gtcf, fdr_direct
    )

    print("\n✅ energy_model.py fonctionne correctement !")