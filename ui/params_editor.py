"""
Interface pour modifier les paramètres de simulation
"""
import streamlit as st


def render_params_editor():
    """
    Affiche l'interface de configuration des paramètres.
    
    Returns:
        config: Dictionnaire avec tous les paramètres
    """
    st.sidebar.header("⚙️ Configuration")
    
    with st.sidebar.expander("🌐 Paramètres du réseau", expanded=True):
        num_nodes = st.slider("Nombre de nœuds", 
                              min_value=10, max_value=100, value=20)
        area_size = st.slider("Taille de la zone (m)", 
                              min_value=50, max_value=200, value=100)
        initial_energy = st.slider("Énergie initiale (J)", 
                                   min_value=0.1, max_value=2.0, value=0.5, step=0.1)
        transmission_range = st.slider("Portée radio (m)", 
                                       min_value=20, max_value=50, value=30)
        seed = st.number_input("Graine aléatoire", 
                               min_value=0, max_value=1000, value=42)
    
    with st.sidebar.expander("🎮 Paramètres du jeu", expanded=True):
        max_ch_ratio = st.slider("Ratio max CH", 
                                 min_value=0.1, max_value=0.5, value=0.35, step=0.05)
        min_ch_ratio = st.slider("Ratio min CH", 
                                 min_value=0.05, max_value=0.3, value=0.25, step=0.05)
        alpha = st.slider("Alpha (énergie)", 
                          min_value=0.1, max_value=1.0, value=0.5, step=0.1)
        beta = st.slider("Beta (distance)", 
                         min_value=0.1, max_value=1.0, value=0.3, step=0.1)
        gamma = st.slider("Gamma (voisins)", 
                          min_value=0.1, max_value=1.0, value=0.2, step=0.1)
    
    with st.sidebar.expander("⚡ Paramètres de simulation", expanded=True):
        n_rounds = st.slider("Nombre de rounds", 
                            min_value=500, max_value=5000, value=2000, step=500)
        leach_p = st.slider("Probabilité LEACH", 
                           min_value=0.01, max_value=0.2, value=0.05, step=0.01)
    
    config = {
        "num_nodes": num_nodes,
        "area_size": area_size,
        "initial_energy": initial_energy,
        "transmission_range": transmission_range,
        "seed": seed,
        "max_ch_ratio": max_ch_ratio,
        "min_ch_ratio": min_ch_ratio,
        "alpha": alpha,
        "beta": beta,
        "gamma": gamma,
        "n_rounds": n_rounds,
        "leach_p": leach_p,
    }
    
    return config


def display_simulation_stats(metrics):
    """Affiche les statistiques de simulation"""
    st.subheader("📊 Statistiques de simulation")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("1er mort", f"Round {metrics.get('first_death', 'N/A')}")
    
    with col2:
        st.metric("50% morts", f"Round {metrics.get('half_death', 'N/A')}")
    
    with col3:
        st.metric("Énergie moyenne/round", 
                  f"{metrics.get('avg_consumption', 0)*1000:.2f} mJ")
    
    with col4:
        st.metric("CH moyens", f"{metrics.get('avg_ch', 0):.1f}")