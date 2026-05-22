"""
Application Streamlit principale — Interface utilisateur WSN Game Theory
"""
import streamlit as st
import sys
import os

# Ajouter le chemin du projet
sys.path.insert(0, os.path.dirname(__file__))

# Imports des modules
from engine.wsn_model import WSNModel
from engine.game_theory import GameTheoryEngine
from engine.optimization import OptimizationEngine
from algorithms.cluster_formation import ClusterFormation
from algorithms.energy_model import EnergyModel
from algorithms.best_response import BestResponseDynamics

from ui.network_viz import create_interactive_network, save_network_html
from ui.charts import (create_energy_evolution_chart, create_convergence_chart,
                       create_comparison_chart, create_cluster_distribution_chart)
from ui.params_editor import render_params_editor, display_simulation_stats
from utils.export import export_history_to_csv, export_metrics_to_csv

# Configuration de la page
st.set_page_config(
    page_title="WSN Game Theory",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Titre
st.title("📡 WSN Game Theory — Formation de clusters intelligente")
st.markdown("""
**Projet :** Application de la théorie des jeux aux réseaux de capteurs sans fil  
**Objectif :** Optimiser la durée de vie du réseau via Nash Equilibrium  
**Équipe :** 7 membres
""")

# Sidebar avec paramètres
config = render_params_editor()

# Initialisation session state
if 'wsn' not in st.session_state:
    st.session_state.wsn = None
if 'profile' not in st.session_state:
    st.session_state.profile = None
if 'history' not in st.session_state:
    st.session_state.history = None

# Onglets principaux
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🌐 Réseau", 
    "🎮 Théorie des jeux", 
    "⚡ Simulation", 
    "📊 Comparaison",
    "💾 Export"
])

# ── TAB 1 : Réseau ──────────────────────────────────────────────────────
with tab1:
    st.header("🌐 Topologie du réseau")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if st.button("🔄 Générer le réseau", type="primary"):
            with st.spinner("Création du réseau..."):
                st.session_state.wsn = WSNModel(
                    num_nodes=config["num_nodes"],
                    area_size=config["area_size"],
                    initial_energy=config["initial_energy"],
                    seed=config["seed"]
                )
                st.success(f"Réseau créé : {config['num_nodes']} nœuds")
        
        if st.session_state.wsn:
            # Statistiques
            stats = st.session_state.wsn.get_stats()
            st.metric("Nœuds actifs", stats["alive_nodes"])
            st.metric("Liens", stats["num_edges"])
            st.metric("Énergie totale", f"{stats['total_energy']:.2f} J")
            
            # Visualisation PyVis
            st.subheader("Visualisation interactive")
            net = create_interactive_network(st.session_state.wsn)
            net.save_graph("temp_network.html")
            st.components.v1.html(
                open("temp_network.html", "r", encoding="utf-8").read(),
                height=600
            )

# ── TAB 2 : Théorie des jeux ───────────────────────────────────────
with tab2:
    st.header("🎮 Formation de clusters par Nash Equilibrium")
    
    if st.session_state.wsn is None:
        st.warning("⚠️ Veuillez d'abord générer un réseau dans l'onglet 'Réseau'")
    else:
        if st.button("🚀 Lancer GTCF", type="primary"):
            with st.spinner("Formation des clusters..."):
                # Créer les objets localement (pas besoin de les stocker)
                gt = GameTheoryEngine(st.session_state.wsn)
                cf = ClusterFormation(
                    st.session_state.wsn, gt,
                    max_ch_ratio=config["max_ch_ratio"],
                    min_ch_ratio=config["min_ch_ratio"]
                )
                
                # Lancer l'algorithme
                profile, converged, n_iter = cf.run(max_iterations=50, verbose=False)
                
                # Stocker seulement les résultats utiles
                st.session_state.profile = profile
                st.session_state.cluster_stats = cf.get_cluster_stats(profile)
                
                # Afficher les résultats
                st.success(f"✅ Convergence en {n_iter} itérations")
                st.info(f"📊 Nash Equilibrium : {'Atteint' if converged else 'Non atteint'}")
                
                stats = st.session_state.cluster_stats
                st.write(f"**Nombre de clusters :** {stats.get('num_clusters', 0)}")
                st.write(f"**CH formés :** {stats.get('cluster_heads', [])}")
                st.write(f"**Taille moyenne :** {stats.get('avg_cluster_size', 0):.1f} nœuds")
                
                # Visualisation (optionnelle)
                col1, col2 = st.columns(2)
                with col1:
                    if stats.get('cluster_sizes'):
                        fig = create_cluster_distribution_chart(stats['cluster_sizes'])
                        st.plotly_chart(fig, use_container_width=True)
                        
# ── TAB 3 : Simulation énergétique ─────────────────────────────────────
with tab3:
    st.header("⚡ Simulation de consommation d'énergie")
    
    if st.session_state.wsn is None or st.session_state.profile is None:
        st.warning("⚠️ Veuillez d'abord former les clusters dans l'onglet 'Théorie des jeux'")
    else:
        if st.button("▶️ Lancer la simulation", type="primary"):
            with st.spinner("Simulation en cours..."):
                em = EnergyModel(st.session_state.wsn)
                
                # Simulation GTCF
                st.session_state.wsn.reset_network()
                history_gtcf, fdr_gtcf = em.simulate_multi_rounds(
                    st.session_state.profile, 
                    ClusterFormation(st.session_state.wsn, 
                                   GameTheoryEngine(st.session_state.wsn),
                                   config["max_ch_ratio"], 
                                   config["min_ch_ratio"]),
                    n_rounds=config["n_rounds"]
                )
                st.session_state.history = history_gtcf
                
                st.success(f"✅ Simulation terminée")
                st.info(f"💀 Premier mort : Round {fdr_gtcf}")
                
                # Graphique
                fig = create_energy_evolution_chart(history_gtcf)
                st.plotly_chart(fig, use_container_width=True)

# ── TAB 4 : Comparaison ────────────────────────────────────────────────
with tab4:
    st.header("📊 Comparaison GTCF vs LEACH vs Centralisé")
    
    if st.session_state.history is None:
        st.warning("⚠️ Veuillez d'abord lancer la simulation dans l'onglet 'Simulation'")
    else:
        if st.button(" Lancer la comparaison complète", type="primary"):
            with st.spinner("Comparaison en cours..."):
                # Recréer les objets pour la comparaison
                wsn_temp = WSNModel(
                    config["num_nodes"], config["area_size"],
                    config["initial_energy"], config["seed"]
                )
                gt_temp = GameTheoryEngine(wsn_temp)
                cf_temp = ClusterFormation(wsn_temp, gt_temp,
                                          config["max_ch_ratio"], config["min_ch_ratio"])
                em_temp = EnergyModel(wsn_temp)
                opt = OptimizationEngine(wsn_temp, gt_temp, cf_temp, em_temp)
                
                # GTCF
                profile_gtcf, _, _ = cf_temp.run(max_iterations=50, verbose=False)
                history_gtcf, fdr_gtcf = em_temp.simulate_multi_rounds(
                    profile_gtcf, cf_temp, n_rounds=config["n_rounds"]
                )
                
                # LEACH
                history_leach, fdr_leach = opt.run_leach(
                    n_rounds=config["n_rounds"], p_ch=config["leach_p"]
                )
                
                # Centralisé
                history_central, fdr_central = opt.run_centralized_optimal(
                    n_rounds=config["n_rounds"]
                )
                
                # Métriques
                m_gtcf = opt.compute_metrics(history_gtcf, "GTCF")
                m_leach = opt.compute_metrics(history_leach, "LEACH")
                m_central = opt.compute_metrics(history_central, "Centralisé")
                
                # Affichage
                st.subheader("📈 Comparaison visuelle")
                results = {
                    "GTCF": history_gtcf,
                    "LEACH": history_leach,
                    "Centralisé": history_central
                }
                fig = create_comparison_chart(results)
                st.plotly_chart(fig, use_container_width=True)
                
                # Tableau
                st.subheader("📋 Tableau comparatif")
                import pandas as pd
                df = pd.DataFrame([m_gtcf, m_leach, m_central])
                st.dataframe(df)
                
                # Gain
                gain = ((m_gtcf["first_death"] - m_leach["first_death"]) / 
                       m_leach["first_death"] * 100)
                st.success(f"🎯 GTCF améliore la durée de vie de **+{gain:.1f}%** vs LEACH")

# ── TAB 5 : Export ─────────────────────────────────────────────────────
with tab5:
    st.header("💾 Export des résultats")
    
    if st.session_state.history:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Historique de simulation")
            export_history_to_csv(st.session_state.history, "simulation_results.csv")
            with open("simulation_results.csv", "r") as f:
                st.download_button(
                    label="📥 Télécharger CSV",
                    data=f.read(),
                    file_name="simulation_results.csv",
                    mime="text/csv"
                )
        
        with col2:
            st.subheader("Rapport complet")
            st.json({
                "configuration": config,
                "dernier_round": st.session_state.history[-1] if st.session_state.history else None
            })
    else:
        st.info("ℹ️ Lancez d'abord une simulation pour exporter les résultats")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray;'>
    <p>Projet WSN — Théorie des jeux & Réseaux de capteurs sans fil</p>
</div>
""", unsafe_allow_html=True)