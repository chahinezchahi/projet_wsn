"""
Visualisation interactive du réseau WSN avec PyVis
"""
from pyvis.network import Network
import networkx as nx


def create_interactive_network(wsn_model, profile=None, title="Réseau WSN"):
    """
    Crée une visualisation interactive PyVis du réseau.
    
    Args:
        wsn_model: Instance de WSNModel
        profile: Dictionnaire {node_id: strategy} où strategy=0 (CH) ou 1 (Membre)
        title: Titre de la visualisation
    
    Returns:
        network: Objet Network PyVis
    """
    net = Network(height="600px", width="100%", bgcolor="#f8f9fa", 
                  font_color="black", directed=False)
    
    # Récupérer positions
    pos = nx.get_node_attributes(wsn_model.graph, "pos")
    
    # Ajouter les nœuds
    for node_id, data in wsn_model.graph.nodes(data=True):
        if not data["is_alive"]:
            continue
            
        # Déterminer la couleur selon le rôle
        if profile and node_id in profile:
            if profile[node_id] == 0:  # CH
                color = "#ff4444"  # Rouge
                size = 30
                label = f"CH{node_id}"
            else:  # Membre
                color = "#44aaff"  # Bleu
                size = 20
                label = str(node_id)
        else:
            color = "#44aa44"  # Vert
            size = 20
            label = str(node_id)
        
        # Ajouter le nœud
        net.add_node(
            node_id,
            label=label,
            title=f"Nœud {node_id}\nÉnergie: {data['energy']:.3f} J\n"
                  f"Position: ({data['pos'][0]:.1f}, {data['pos'][1]:.1f})",
            color=color,
            size=size,
            x=data['pos'][0],
            y=data['pos'][1]
        )
    
    # Ajouter les arêtes
    for edge in wsn_model.graph.edges(data=True):
        u, v, data = edge
        if (wsn_model.graph.nodes[u]["is_alive"] and 
            wsn_model.graph.nodes[v]["is_alive"]):
            net.add_edge(u, v, width=1, color="#cccccc")
    
    # Ajouter la Base Station
    bs_x, bs_y = wsn_model.base_station
    net.add_node(
        "BS",
        label="📡 BS",
        title=f"Base Station\nPosition: ({bs_x}, {bs_y})",
        color="#ffd700",  # Or
        size=40,
        x=bs_x,
        y=bs_y,
        borderWidth=3,
        borderWidthSelected=5
    )
    
    # Configuration
    net.set_options("""
    var options = {
        "physics": {
            "enabled": true,
            "stabilization": {
                "enabled": true,
                "iterations": 100
            },
            "barnesHut": {
                "gravitationalConstant": -2000,
                "springConstant": 0.04,
                "springLength": 95
            }
        },
        "interaction": {
            "hover": true,
            "tooltipDelay": 200,
            "hideEdgesOnDrag": false
        }
    }
    """)
    
    return net


def save_network_html(net, filename="network_viz.html"):
    """Sauvegarde la visualisation en HTML"""
    net.save_graph(filename)
    print(f"  💾 Visualisation sauvegardée : {filename}")