import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
import random
import math

class WSNModel:
    """
    Modèle de réseau de capteurs sans fil (WSN).
    Chaque nœud = un capteur avec position, énergie, et rôle possible.
    """

    def __init__(self, num_nodes=20, area_size=100, initial_energy=1.0, seed=42):
        """
        Paramètres :
          num_nodes     : nombre de capteurs dans le réseau
          area_size     : taille de la zone (carré area_size x area_size mètres)
          initial_energy: énergie initiale de chaque nœud (en Joules)
          seed          : graine aléatoire pour la reproductibilité
        """
        random.seed(seed)
        np.random.seed(seed)

        self.num_nodes = num_nodes
        self.area_size = area_size
        self.initial_energy = initial_energy

        # La station de base (base station) est au centre
        self.base_station = (area_size / 2, area_size / 2)

        # Le graphe NetworkX représente le réseau
        self.graph = nx.Graph()

        # Construction du réseau
        self._create_nodes()
        self._create_edges()

    # ------------------------------------------------------------------ #
    #  Création des nœuds                                                 #
    # ------------------------------------------------------------------ #

    def _create_nodes(self):
        """Place les nœuds aléatoirement dans la zone et initialise leurs attributs."""
        for i in range(self.num_nodes):
            x = random.uniform(0, self.area_size)
            y = random.uniform(0, self.area_size)

            self.graph.add_node(i, **{
                "pos":            (x, y),          # position (x, y)
                "energy":         self.initial_energy,  # énergie courante
                "initial_energy": self.initial_energy,  # énergie de départ (référence)
                "role":           "normal",         # "normal", "cluster_head", "member"
                "cluster_id":     None,             # ID du cluster auquel il appartient
                "is_alive":       True,             # nœud vivant ou mort (énergie épuisée)
                "data_rate":      random.uniform(0.5, 2.0),  # taux de données (Mbps)
                "transmission_range": 30.0,         # portée radio (mètres)
            })

    def _create_edges(self):
        """
        Connecte deux nœuds si leur distance est ≤ à leur portée de transmission.
        On prend la portée minimale des deux nœuds (contrainte physique).
        """
        nodes = list(self.graph.nodes(data=True))
        for i, (u, data_u) in enumerate(nodes):
            for j, (v, data_v) in enumerate(nodes):
                if u >= v:
                    continue
                dist = self._euclidean_distance(data_u["pos"], data_v["pos"])
                max_range = min(data_u["transmission_range"],
                                data_v["transmission_range"])
                if dist <= max_range:
                    self.graph.add_edge(u, v, weight=dist)

    # ------------------------------------------------------------------ #
    #  Utilitaires                                                        #
    # ------------------------------------------------------------------ #

    def _euclidean_distance(self, pos1, pos2):
        """Distance euclidienne entre deux positions (x, y)."""
        return math.sqrt((pos1[0] - pos2[0]) ** 2 + (pos1[1] - pos2[1]) ** 2)

    def get_distance(self, node1, node2):
        """Distance entre deux nœuds identifiés par leur ID."""
        pos1 = self.graph.nodes[node1]["pos"]
        pos2 = self.graph.nodes[node2]["pos"]
        return self._euclidean_distance(pos1, pos2)

    def get_distance_to_base(self, node):
        """Distance d'un nœud à la station de base."""
        pos = self.graph.nodes[node]["pos"]
        return self._euclidean_distance(pos, self.base_station)

    def get_neighbors(self, node):
        """Retourne la liste des voisins d'un nœud (nœuds vivants uniquement)."""
        return [
            n for n in self.graph.neighbors(node)
            if self.graph.nodes[n]["is_alive"]
        ]

    def get_alive_nodes(self):
        """Retourne tous les nœuds encore vivants."""
        return [
            n for n, data in self.graph.nodes(data=True)
            if data["is_alive"]
        ]

    def get_cluster_heads(self):
        """Retourne tous les nœuds ayant le rôle 'cluster_head'."""
        return [
            n for n, data in self.graph.nodes(data=True)
            if data["role"] == "cluster_head" and data["is_alive"]
        ]

    # ------------------------------------------------------------------ #
    #  Gestion de l'énergie                                               #
    # ------------------------------------------------------------------ #

    def consume_energy(self, node, amount):
        """
        Consomme de l'énergie sur un nœud.
        Si l'énergie tombe à 0 ou moins → le nœud est déclaré mort.
        """
        if not self.graph.nodes[node]["is_alive"]:
            return  # nœud déjà mort, rien à faire

        self.graph.nodes[node]["energy"] -= amount

        if self.graph.nodes[node]["energy"] <= 0:
            self.graph.nodes[node]["energy"]  = 0
            self.graph.nodes[node]["is_alive"] = False
            self.graph.nodes[node]["role"]     = "dead"
            print(f"  ⚠️  Nœud {node} est mort (énergie épuisée).")

    def get_total_energy(self):
        """Énergie totale restante dans tout le réseau."""
        return sum(
            data["energy"]
            for _, data in self.graph.nodes(data=True)
            if data["is_alive"]
        )

    def get_network_lifetime(self):
        """
        Indicateur de durée de vie : proportion de nœuds encore vivants.
        1.0 = tous vivants, 0.0 = tous morts.
        """
        alive = len(self.get_alive_nodes())
        return alive / self.num_nodes

    # ------------------------------------------------------------------ #
    #  Réinitialisation                                                   #
    # ------------------------------------------------------------------ #

    def reset_roles(self):
        """Remet tous les rôles à 'normal' et efface les IDs de clusters."""
        for node in self.graph.nodes():
            if self.graph.nodes[node]["is_alive"]:
                self.graph.nodes[node]["role"]       = "normal"
                self.graph.nodes[node]["cluster_id"] = None

    def reset_network(self):
        """Remet le réseau à son état initial (énergie pleine, tous vivants)."""
        for node in self.graph.nodes():
            self.graph.nodes[node]["energy"]   = self.initial_energy
            self.graph.nodes[node]["is_alive"] = True
            self.graph.nodes[node]["role"]     = "normal"
            self.graph.nodes[node]["cluster_id"] = None

    # ------------------------------------------------------------------ #
    #  Statistiques                                                       #
    # ------------------------------------------------------------------ #

    def get_stats(self):
        """Retourne un dictionnaire de statistiques réseau."""
        alive_nodes = self.get_alive_nodes()
        energies    = [self.graph.nodes[n]["energy"] for n in alive_nodes]

        return {
            "total_nodes":       self.num_nodes,
            "alive_nodes":       len(alive_nodes),
            "dead_nodes":        self.num_nodes - len(alive_nodes),
            "total_energy":      self.get_total_energy(),
            "average_energy":    np.mean(energies) if energies else 0,
            "min_energy":        np.min(energies)  if energies else 0,
            "max_energy":        np.max(energies)  if energies else 0,
            "network_lifetime":  self.get_network_lifetime(),
            "num_edges":         self.graph.number_of_edges(),
            "cluster_heads":     len(self.get_cluster_heads()),
        }

    # ------------------------------------------------------------------ #
    #  Visualisation                                                      #
    # ------------------------------------------------------------------ #

    def visualize(self, title="Topologie du réseau WSN", save_path=None):
        """
        Affiche la topologie du réseau avec matplotlib.
        - Nœuds verts  = nœuds normaux vivants
        - Nœuds rouges = cluster heads
        - Nœuds gris   = nœuds morts
        - Étoile bleue = station de base
        """
        fig, ax = plt.subplots(1, 1, figsize=(10, 8))

        pos      = nx.get_node_attributes(self.graph, "pos")
        roles    = nx.get_node_attributes(self.graph, "role")
        is_alive = nx.get_node_attributes(self.graph, "is_alive")

        # Séparer les nœuds par type
        normal_nodes = [n for n in self.graph.nodes()
                        if is_alive[n] and roles[n] != "cluster_head"]
        ch_nodes     = [n for n in self.graph.nodes()
                        if is_alive[n] and roles[n] == "cluster_head"]
        dead_nodes   = [n for n in self.graph.nodes() if not is_alive[n]]

        # Dessiner les arêtes
        nx.draw_networkx_edges(self.graph, pos, ax=ax,
                               alpha=0.2, edge_color="gray", width=0.5)

        # Dessiner les nœuds normaux
        nx.draw_networkx_nodes(self.graph, pos, nodelist=normal_nodes, ax=ax,
                               node_color="green", node_size=150, alpha=0.8,
                               label="Nœud normal")

        # Dessiner les cluster heads
        if ch_nodes:
            nx.draw_networkx_nodes(self.graph, pos, nodelist=ch_nodes, ax=ax,
                                   node_color="red", node_size=400,
                                   node_shape="s", alpha=0.9,
                                   label="Cluster Head")

        # Dessiner les nœuds morts
        if dead_nodes:
            nx.draw_networkx_nodes(self.graph, pos, nodelist=dead_nodes, ax=ax,
                                   node_color="gray", node_size=80, alpha=0.4,
                                   label="Mort")

        # Labels des nœuds
        nx.draw_networkx_labels(self.graph, pos, ax=ax, font_size=7)

        # Station de base
        ax.plot(*self.base_station, marker="*", color="blue",
                markersize=20, label="Station de base", zorder=5)
        ax.annotate("BS", xy=self.base_station,
                    xytext=(self.base_station[0] + 2, self.base_station[1] + 2),
                    fontsize=9, color="blue")

        ax.set_xlim(-5, self.area_size + 5)
        ax.set_ylim(-5, self.area_size + 5)
        ax.set_xlabel("X (mètres)")
        ax.set_ylabel("Y (mètres)")
        ax.set_title(title)
        ax.legend(loc="upper right")
        ax.grid(True, alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches="tight")
            print(f"  💾 Figure sauvegardée : {save_path}")

        plt.show()
        return fig


# ====================================================================== #
#  TEST RAPIDE                                                            #
# ====================================================================== #

if __name__ == "__main__":
    print("=" * 50)
    print("  Test de WSNModel")
    print("=" * 50)

    # 1. Créer le réseau
    wsn = WSNModel(num_nodes=20, area_size=100, initial_energy=1.0, seed=42)
    print(f"\n✅ Réseau créé : {wsn.num_nodes} nœuds, "
          f"{wsn.graph.number_of_edges()} liens")

    # 2. Afficher les statistiques initiales
    stats = wsn.get_stats()
    print("\n📊 Statistiques initiales :")
    for k, v in stats.items():
        print(f"   {k:<20} = {v}")

    # 3. Simuler une consommation d'énergie
    print("\n⚡ Simulation : consommation d'énergie...")
    for node in range(5):
        wsn.consume_energy(node, 0.8)   # consomme 80 % de l'énergie

    stats2 = wsn.get_stats()
    print(f"\n   Nœuds vivants : {stats2['alive_nodes']} / {wsn.num_nodes}")
    print(f"   Énergie totale restante : {stats2['total_energy']:.3f} J")

    # 4. Visualiser le réseau
    print("\n🗺️  Affichage de la topologie...")
    wsn.visualize(title="WSN — Test initial (20 nœuds)")

    print("\n✅ wsn_model.py fonctionne correctement !")