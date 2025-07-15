import os
import pyvista as pv
import numpy as np
from pathlib import Path
from datetime import datetime
from plyfile import PlyData

# ==============================================================================
# FUNÇÕES AUXILIARES
# ==============================================================================

def load_ply_with_error(filepath: str):
    """Lê um arquivo .ply e seu campo de erro de forma robusta."""
    try:
        plydata = PlyData.read(filepath)
        mesh = pv.read(filepath) # Usa o leitor padrão para a geometria

        # --- CORREÇÃO PRINCIPAL AQUI ---
        # A lógica agora procura pelo nome de campo correto que o 'compare.py' salva.
        error_field_name = 'scalar_C2M_signed_distances'
        
        if error_field_name in plydata['vertex']._property_lookup:
            mesh[error_field_name] = plydata['vertex'][error_field_name]
            # Adiciona o campo também com o nome 'Distance' para compatibilidade interna
            mesh['Distance'] = mesh[error_field_name] 
            return mesh
        # Mantemos a verificação por 'Distance' como um fallback, caso você use outros arquivos
        elif 'Distance' in plydata['vertex']._property_lookup:
            mesh['Distance'] = plydata['vertex']['Distance']
            return mesh
        else:
            print(f"AVISO: Nenhum campo de erro conhecido encontrado em {filepath.name}")
            return None
        # --- FIM DA CORREÇÃO ---
            
    except Exception as e:
        print(f"Erro ao ler o arquivo {filepath}: {e}")
        return None

def get_cell_errors(mesh):
    """
    Calcula o erro médio para cada polígono (célula) da malha.
    O erro de uma célula é a média dos erros de seus pontos.
    """
    cell_errors = []
    cell_conn = mesh.faces.reshape(-1, 4)[:, 1:] # Pega os índices dos pontos por face
    point_errors = np.abs(mesh.point_data['Distance']) # Usa o erro absoluto
    
    for cell in cell_conn:
        # Pega os erros dos pontos da célula atual e calcula a média
        errors_in_cell = point_errors[cell]
        cell_errors.append(np.mean(errors_in_cell))
        
    return np.array(cell_errors)


# ==============================================================================
# LÓGICA PRINCIPAL DA ANÁLISE
# ==============================================================================

def find_threshold_and_analyze(mesh_adapt, mesh_unif, target_percentage):
    """
    Calcula o limiar de erro para capturar a porcentagem alvo de polígonos
    e retorna um dicionário com os resultados da análise.
    """
    if 'Distance' not in mesh_adapt.point_data or 'Distance' not in mesh_unif.point_data:
        return None

    # 1. Calcula o erro por polígono para cada malha
    cell_errors_adapt = get_cell_errors(mesh_adapt)
    cell_errors_unif = get_cell_errors(mesh_unif)

    # 2. Encontra o valor do limiar para cada malha que corresponde à porcentagem alvo
    # Usamos o percentil (100 - target_percentage) para encontrar os X% piores
    percentile_to_find = 100 - target_percentage
    threshold_adapt = np.percentile(cell_errors_adapt, percentile_to_find)
    threshold_unif = np.percentile(cell_errors_unif, percentile_to_find)

    # 3. Heurística: Usa o menor dos dois limiares como o limiar comum
    common_threshold = min(threshold_adapt, threshold_unif)
    
    # 4. Aplica o limiar comum e analisa os resultados
    high_error_cells_adapt = cell_errors_adapt[cell_errors_adapt >= common_threshold]
    high_error_cells_unif = cell_errors_unif[cell_errors_unif >= common_threshold]
    
    total_cells_adapt = mesh_adapt.n_cells
    total_cells_unif = mesh_unif.n_cells
    
    # Calcula a porcentagem real de polígonos capturados com o limiar comum
    percent_captured_adapt = (len(high_error_cells_adapt) / total_cells_adapt) * 100
    percent_captured_unif = (len(high_error_cells_unif) / total_cells_unif) * 100

    # Retorna um dicionário com todos os dados pertinentes
    analysis_results = {
        "target_percentage": target_percentage,
        "common_threshold_found": common_threshold,
        "adapt_total_cells": total_cells_adapt,
        "adapt_high_error_cells": len(high_error_cells_adapt),
        "adapt_percent_captured": percent_captured_adapt,
        "unif_total_cells": total_cells_unif,
        "unif_high_error_cells": len(high_error_cells_unif),
        "unif_percent_captured": percent_captured_unif
    }
    
    return analysis_results

def save_threshold_report(results, output_path, base_name):
    """Salva o relatório da análise de limiar em um arquivo de texto."""
    if results is None: return
    
    filepath = Path(output_path) / f"relatorio_limiar_{base_name}.txt"
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(filepath, 'w') as f:
        f.write("=" * 60 + "\n")
        f.write(f"Relatório de Análise de Limiar de Erro para: {base_name}\n")
        f.write(f"Gerado em: {now}\n")
        f.write("=" * 60 + "\n\n")
        
        f.write(f"Porcentagem Alvo de Piores Polígonos: {results['target_percentage']:.2f}%\n")
        f.write(f"Limiar de Erro Comum Encontrado: {results['common_threshold_found']:.8f}\n\n")

        f.write("--- Resultados para Malha Adaptativa ---\n")
        f.write(f"Polígonos Totais: {results['adapt_total_cells']}\n")
        f.write(f"Polígonos com Erro >= Limiar: {results['adapt_high_error_cells']}\n")
        f.write(f"Porcentagem Real Capturada: {results['adapt_percent_captured']:.2f}%\n\n")

        f.write("--- Resultados para Malha Uniforme ---\n")
        f.write(f"Polígonos Totais: {results['unif_total_cells']}\n")
        f.write(f"Polígonos com Erro >= Limiar: {results['unif_high_error_cells']}\n")
        f.write(f"Porcentagem Real Capturada: {results['unif_percent_captured']:.2f}%\n\n")
        
        f.write("=" * 60 + "\nFim do Relatório.\n")

    print(f"Relatório de limiar salvo em '{filepath}'")

# ==============================================================================
# PONTO DE ENTRADA PRINCIPAL
# ==============================================================================

def main():
    """
    Função principal que executa a análise de limiar em lote para todos os LODs.
    """
    # --- CONFIGURAÇÃO ---
    TARGET_WORST_PERCENTAGE = 5.0  # Alvo: encontrar o limiar para os 10% piores polígonos
    
    DIR_ADAPTIVE = "output_adaptativa"
    DIR_UNIFORM = "output_uniforme"
    DIR_OUTPUT_REPORTS = "results_analysis"
    # --------------------
    
    os.makedirs(DIR_OUTPUT_REPORTS, exist_ok=True)
    
    files_adaptive = sorted(Path(DIR_ADAPTIVE).glob('*_com_erro.ply'))
    files_uniform = sorted(Path(DIR_UNIFORM).glob('*_com_erro.ply'))

    if not files_adaptive or not files_uniform:
        print("Erro: Arquivos de entrada não encontrados. "
              "Execute o script 'compare.py' primeiro.")
        return

    num_pairs = min(len(files_adaptive), len(files_uniform))
    print(f"Análise de Limiar iniciada para {num_pairs} pares de LODs...\n")

    for i in range(num_pairs):
        path_adapt = files_adaptive[i]
        path_unif = files_uniform[i]
        
        base_name = path_adapt.stem.replace('_com_erro', '')
        print("-" * 60 + f"\nProcessando par: {base_name}\n" + "-" * 60)
        
        mesh_adapt = load_ply_with_error(path_adapt)
        mesh_unif = load_ply_with_error(path_unif)

        if mesh_adapt and mesh_unif:
            # Executa a análise para encontrar o limiar e obter as estatísticas
            analysis_results = find_threshold_and_analyze(mesh_adapt, mesh_unif, TARGET_WORST_PERCENTAGE)
            
            # Salva o relatório
            save_threshold_report(analysis_results, DIR_OUTPUT_REPORTS, base_name)
            
                        # (Opcional) Visualização 3D dos polígonos com erro alto
            if analysis_results:
                threshold = analysis_results['common_threshold_found']
                
                # Usa o método de threshold nativo do PyVista, mas nos dados das células
                mesh_adapt.cell_data['cell_error'] = get_cell_errors(mesh_adapt)
                mesh_unif.cell_data['cell_error'] = get_cell_errors(mesh_unif)
                
                high_error_part_adapt = mesh_adapt.threshold(threshold, scalars='cell_error')
                high_error_part_unif = mesh_unif.threshold(threshold, scalars='cell_error')
                
                # --- CORREÇÃO FINAL AQUI ---
                # Define o título da janela no construtor do Plotter
                window_title = f"Visualização dos {TARGET_WORST_PERCENTAGE:.0f}% Piores Polígonos (Limiar: {threshold:.6f})"
                
                plotter = pv.Plotter(
                    shape=(1, 2), 
                    window_size=[1600, 800],
                    # Usa o argumento 'title' ou 'window_name' que é compatível
                    title=window_title 
                )
                # Remove a chamada .suptitle() que causava o erro
                # plotter.suptitle(...) 
                # --- FIM DA CORREÇÃO ---
                
                plotter.subplot(0, 0); plotter.add_text("Adaptativa", font_size=12)
                plotter.add_mesh(mesh_adapt, style='wireframe', color='gray', opacity=0.1)
                plotter.add_mesh(high_error_part_adapt, color='red')
                
                plotter.subplot(0, 1); plotter.add_text("Uniforme", font_size=12)
                plotter.add_mesh(mesh_unif, style='wireframe', color='gray', opacity=0.1)
                plotter.add_mesh(high_error_part_unif, color='red')
                
                plotter.link_views(); plotter.camera_position = 'xy'
                print(f"Exibindo visualização para {base_name}. Feche para continuar...")
                plotter.show()
        
        print("\n")
        
    print("Análise de limiar em lote concluída!")

if __name__ == "__main__":
    main()