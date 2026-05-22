"""
Export des résultats en CSV et autres formats
"""
import csv
import json
from datetime import datetime


def export_history_to_csv(history, filename="simulation_results.csv"):
    """
    Exporte l'historique de simulation en CSV.
    
    Args:
        history: Liste de dict avec les résultats
        filename: Nom du fichier de sortie
    """
    if not history:
        print("  ⚠️  Aucun historique à exporter")
        return
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=history[0].keys())
        writer.writeheader()
        writer.writerows(history)
    
    print(f"  💾 Résultats exportés : {filename}")


def export_metrics_to_csv(metrics_list, filename="comparison_results.csv"):
    """
    Exporte les métriques de comparaison en CSV.
    
    Args:
        metrics_list: Liste de dict de métriques
        filename: Nom du fichier de sortie
    """
    if not metrics_list:
        print("  ⚠️  Aucune métrique à exporter")
        return
    
    fieldnames = list(metrics_list[0].keys())
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(metrics_list)
    
    print(f"  💾 Comparaison exportée : {filename}")


def export_cluster_info(profile, cluster_stats, filename="cluster_info.json"):
    """
    Exporte les informations sur les clusters en JSON.
    
    Args:
        profile: Dictionnaire {node_id: strategy}
        cluster_stats: Statistiques des clusters
        filename: Nom du fichier de sortie
    """
    data = {
        "timestamp": datetime.now().isoformat(),
        "profile": {str(k): v for k, v in profile.items()},
        "cluster_stats": {
            str(k): v if not isinstance(v, list) else [str(x) for x in v]
            for k, v in cluster_stats.items()
        }
    }
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"  💾 Info clusters exportée : {filename}")


def export_full_report(config, metrics_list, filename="report.json"):
    """
    Exporte un rapport complet de la simulation.
    
    Args:
        config: Configuration utilisée
        metrics_list: Liste des métriques
        filename: Nom du fichier de sortie
    """
    report = {
        "timestamp": datetime.now().isoformat(),
        "configuration": config,
        "results": {m["name"]: m for m in metrics_list}
    }
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"  💾 Rapport complet exporté : {filename}")


def download_button_csv(data, filename, label="📥 Télécharger CSV"):
    """
    Crée un bouton de téléchargement pour Streamlit.
    
    Args:
        data: Liste de dict à exporter
        filename: Nom du fichier
        label: Texte du bouton
    
    Returns:
        Bouton Streamlit
    """
    import streamlit as st
    import io
    
    output = io.StringIO()
    if data:
        writer = csv.DictWriter(output, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    
    st.download_button(
        label=label,
        data=output.getvalue(),
        file_name=filename,
        mime="text/csv"
    )