"""
Graphiques interactifs avec Plotly
"""
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import numpy as np


def create_energy_evolution_chart(history, title="Évolution de l'énergie"):
    """
    Crée un graphique de l'évolution de l'énergie et des nœuds vivants.
    
    Args:
        history: Liste de dict avec keys: round, alive_nodes, total_energy
        title: Titre du graphique
    
    Returns:
        fig: Figure Plotly
    """
    rounds = [h["round"] for h in history]
    alive = [h["alive_nodes"] for h in history]
    energy = [h["total_energy"] for h in history]
    
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.1,
        subplot_titles=("Nœuds vivants", "Énergie totale (J)")
    )
    
    # Nœuds vivants
    fig.add_trace(
        go.Scatter(x=rounds, y=alive, mode="lines+markers",
                   name="Nœuds vivants", line=dict(color="green", width=2),
                   marker=dict(size=4)),
        row=1, col=1
    )
    
    # Énergie
    fig.add_trace(
        go.Scatter(x=rounds, y=energy, mode="lines+markers",
                   name="Énergie totale", line=dict(color="blue", width=2),
                   marker=dict(size=4)),
        row=2, col=1
    )
    
    fig.update_layout(
        height=600,
        title_text=title,
        showlegend=False,
        hovermode="x unified"
    )
    
    fig.update_xaxes(title_text="Round", row=2, col=1)
    fig.update_yaxes(title_text="Nombre de nœuds", row=1, col=1)
    fig.update_yaxes(title_text="Énergie (J)", row=2, col=1)
    
    return fig


def create_convergence_chart(utilities, deviations, title="Convergence vers Nash"):
    """
    Crée un graphique de convergence des best-response dynamics.
    
    Args:
        utilities: Liste des utilités totales par itération
        deviations: Liste du nombre de déviations par itération
        title: Titre du graphique
    
    Returns:
        fig: Figure Plotly
    """
    iterations = list(range(len(utilities)))
    
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        subplot_titles=("Utilité totale", "Nombre de déviations")
    )
    
    # Utilité
    fig.add_trace(
        go.Scatter(x=iterations, y=utilities, mode="lines+markers",
                   name="Utilité", line=dict(color="blue", width=2),
                   marker=dict(size=5)),
        row=1, col=1
    )
    
    # Déviations
    fig.add_trace(
        go.Bar(x=iterations, y=deviations, name="Déviations",
               marker_color="orange"),
        row=2, col=1
    )
    
    fig.update_layout(
        height=600,
        title_text=title,
        showlegend=False,
        hovermode="x unified"
    )
    
    fig.update_xaxes(title_text="Itération", row=2, col=1)
    fig.update_yaxes(title_text="Utilité", row=1, col=1)
    fig.update_yaxes(title_text="Déviations", row=2, col=1)
    
    return fig


def create_comparison_chart(results_dict, title="Comparaison des méthodes"):
    """
    Crée un graphique comparatif de plusieurs méthodes.
    
    Args:
        results_dict: Dict {method_name: history}
        title: Titre du graphique
    
    Returns:
        fig: Figure Plotly
    """
    fig = go.Figure()
    
    colors = {"GTCF": "green", "LEACH": "red", "Centralisé": "blue", "Direct": "purple"}
    
    for name, history in results_dict.items():
        rounds = [h["round"] for h in history]
        alive = [h["alive_nodes"] for h in history]
        
        color = colors.get(name, "gray")
        fig.add_trace(
            go.Scatter(x=rounds, y=alive, mode="lines+markers",
                       name=name, line=dict(color=color, width=2),
                       marker=dict(size=4))
        )
    
    fig.update_layout(
        height=500,
        title=title,
        xaxis_title="Round",
        yaxis_title="Nœuds vivants",
        hovermode="x unified",
        legend=dict(x=0.01, y=0.99)
    )
    
    return fig


def create_cluster_distribution_chart(cluster_sizes, title="Distribution des clusters"):
    """
    Crée un graphique de la distribution des tailles de clusters.
    
    Args:
        cluster_sizes: Dict {ch_id: size}
        title: Titre du graphique
    
    Returns:
        fig: Figure Plotly
    """
    ch_ids = [f"CH{ch}" for ch in cluster_sizes.keys()]
    sizes = list(cluster_sizes.values())
    
    fig = go.Figure(data=[
        go.Bar(x=ch_ids, y=sizes, marker_color="steelblue",
               text=sizes, textposition="auto")
    ])
    
    fig.update_layout(
        title=title,
        xaxis_title="Cluster Head",
        yaxis_title="Nombre de membres",
        showlegend=False
    )
    
    return fig