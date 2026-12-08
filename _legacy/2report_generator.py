import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from plyfile import PlyData
from datetime import datetime
from pathlib import Path
import os

def extrair_erros_de_ply(caminho_arquivo):
    """Lê um arquivo .ply e extrai os valores de erro."""
    try:
        plydata = PlyData.read(caminho_arquivo)
        # Tenta encontrar o campo de erro com ambos os nomes possíveis
        if 'Distance' in plydata['vertex']._property_lookup:
            erros = plydata['vertex']['Distance']
        elif 'scalar_C2M_signed_distances' in plydata['vertex']._property_lookup:
            erros = plydata['vertex']['scalar_C2M_signed_distances']
        else:
            raise KeyError("Nenhum campo de erro ('Distance' ou 'scalar_C2M_signed_distances') encontrado.")
        return np.array(erros)
    except Exception as e:
        print(f"Erro ao ler o arquivo {caminho_arquivo}: {e}")
        return None

def calcular_estatisticas(erros_signed):
    if erros_signed is None: return None
    erros_abs = np.abs(erros_signed)
    return {
        "Erro Médio Absoluto (MAE)": np.mean(erros_abs),
        "Desvio Padrão (Sigma)": np.std(erros_signed),
        "Erro Máximo": np.max(erros_abs),
        "Mediana do Erro Absoluto": np.median(erros_abs),
        "Percentil 95 do Erro Absoluto": np.percentile(erros_abs, 95),
        "Média com Sinal (Bias)": np.mean(erros_signed)
    }

def salvar_relatorio_de_par(stats_adaptativo, stats_uniforme, caminho_saida, nome_base):
    """Formata e salva as estatísticas de um par de LODs em um arquivo de texto."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    caminho_arquivo_saida = Path(caminho_saida) / f"relatorio_{nome_base}.txt"
    
    with open(caminho_arquivo_saida, 'w') as f:
        f.write(f"Relatório de Análise Comparativa para: {nome_base}\n")
        f.write(f"Gerado em: {now}\n" + "="*50 + "\n\n")

        f.write("--- Análise para: Decimação Adaptativa ---\n")
        if stats_adaptativo:
            for key, value in stats_adaptativo.items():
                f.write(f"{key:<35}: {value:.8f}\n")
        
        f.write("\n\n--- Análise para: Decimação Uniforme ---\n")
        if stats_uniforme:
            for key, value in stats_uniforme.items():
                f.write(f"{key:<35}: {value:.8f}\n")
        
        f.write("\n\n" + "="*50 + "\nFim do Relatório.\n")
    print(f"Relatório de estatísticas salvo em '{caminho_arquivo_saida}'")

def plotar_e_salvar_distribuicoes(erros_adaptativo, erros_uniforme, caminho_saida, nome_base):
    """Cria e salva um gráfico de distribuição de erro para um par de LODs."""
    erros_abs_adaptativo = np.abs(erros_adaptativo)
    erros_abs_uniforme = np.abs(erros_uniforme)
    max_lim = max(np.percentile(erros_abs_adaptativo, 99.5), np.percentile(erros_abs_uniforme, 99.5)) * 1.1

    fig, axes = plt.subplots(1, 2, figsize=(15, 7), sharey=True)
    fig.suptitle(f'Distribuição de Erro - {nome_base}', fontsize=16)

    sns.histplot(erros_abs_adaptativo, bins=100, kde=True, ax=axes[0], color='royalblue')
    axes[0].set_title('Adaptativa'); axes[0].set_xlabel('Erro Absoluto')
    axes[0].set_ylabel('Contagem'); axes[0].set_xlim(0, max_lim)

    sns.histplot(erros_abs_uniforme, bins=100, kde=True, ax=axes[1], color='orangered')
    axes[1].set_title('Uniforme'); axes[1].set_xlabel('Erro Absoluto')
    axes[1].set_xlim(0, max_lim)

    for ax in axes: ax.grid(True, linestyle='--', alpha=0.6)
    
    caminho_arquivo_saida = Path(caminho_saida) / f"grafico_distribuicao_{nome_base}.png"
    plt.savefig(caminho_arquivo_saida, dpi=150)
    plt.close(fig) # Fecha a figura para liberar memória
    print(f"Gráfico de distribuição salvo em '{caminho_arquivo_saida}'")


def plotar_e_salvar_comparacoes(erros_adaptativo, erros_uniforme, stats_adaptativo, stats_uniforme, caminho_saida, nome_base):
    """Cria e salva gráficos comparativos (boxplot, barras) para um par de LODs."""
    df_adapt = pd.DataFrame({'Erro': erros_adaptativo, 'Método': 'Adaptativo'})
    df_unif = pd.DataFrame({'Erro': erros_uniforme, 'Método': 'Uniforme'})
    df_boxplot_long = pd.concat([df_adapt, df_unif], ignore_index=True)
    df_stats = pd.DataFrame({'Adaptativo': stats_adaptativo, 'Uniforme': stats_uniforme}).T
    
    fig, axes = plt.subplots(2, 1, figsize=(12, 14))
    fig.suptitle(f'Comparações Sumarizadas - {nome_base}', fontsize=16)

    sns.boxplot(x='Método', y='Erro', data=df_boxplot_long, ax=axes[0], palette=['royalblue', 'orangered'])
    axes[0].set_title('Boxplot dos Erros (com sinal)'); axes[0].set_ylabel('Valor do Erro')
    axes[0].set_xlabel(''); axes[0].grid(True, linestyle='--', alpha=0.6, axis='y')

    df_stats[['Erro Médio Absoluto (MAE)', 'Erro Máximo', 'Percentil 95 do Erro Absoluto']].plot(
        kind='bar', ax=axes[1], color=['royalblue', 'orangered', 'seagreen'], width=0.8
    )
    axes[1].set_title('Comparativo das Principais Métricas de Erro'); axes[1].set_ylabel('Valor')
    axes[1].tick_params(axis='x', rotation=0); axes[1].grid(True, linestyle='--', alpha=0.6, axis='y')
    axes[1].legend(title='Métrica')
    
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    caminho_arquivo_saida = Path(caminho_saida) / f"grafico_comparativo_{nome_base}.png"
    plt.savefig(caminho_arquivo_saida, dpi=150)
    plt.close(fig) # Fecha a figura para liberar memória
    print(f"Gráfico comparativo salvo em '{caminho_arquivo_saida}'")


# --- PONTO DE ENTRADA DO SCRIPT ---
def main():
    """
    Função principal que encontra pares de arquivos LOD, executa a análise
    para cada par e salva os resultados em uma pasta de análise centralizada.
    """
    # --- CONFIGURAÇÃO DOS DIRETÓRIOS ---
    # Diretórios onde o script 'compare.py' salvou os resultados
    dir_adaptativo = "output_adaptativa"
    dir_uniforme = "output_uniforme"
    
    # --- ALTERAÇÃO AQUI: Define uma única pasta para todos os resultados da análise ---
    dir_resultados_analise = "results_analysis"
    # Cria o diretório se ele não existir
    os.makedirs(dir_resultados_analise, exist_ok=True)
    # --- FIM DA ALTERAÇÃO ---

    # Encontra e ordena os arquivos em cada diretório de entrada
    arquivos_adaptativos = sorted(Path(dir_adaptativo).glob('*_com_erro.ply'))
    arquivos_uniformes = sorted(Path(dir_uniforme).glob('*_com_erro.ply'))

    if not arquivos_adaptativos or not arquivos_uniformes:
        print("Erro: Não foram encontrados arquivos de entrada nos diretórios "
              f"'{dir_adaptativo}' e/ou '{dir_uniforme}'.")
        print("Certifique-se de executar o script 'compare.py' primeiro.")
        return

    # Itera sobre o menor número de arquivos para evitar erros de índice
    num_pares = min(len(arquivos_adaptativos), len(arquivos_uniformes))
    print(f"Encontrados {num_pares} pares de LODs para analisar.\n")

    for i in range(num_pares):
        caminho_adaptativo = arquivos_adaptativos[i]
        caminho_uniforme = arquivos_uniformes[i]
        
        # Define um nome base para os arquivos de saída (ex: 'LOD1_adapt')
        nome_base_analise = caminho_adaptativo.stem.replace('_com_erro', '')
        
        print("-" * 60)
        print(f"Analisando par {i+1}: {caminho_adaptativo.name} vs {caminho_uniforme.name}")
        print("-" * 60)
        
        erros_adaptativo = extrair_erros_de_ply(caminho_adaptativo)
        erros_uniforme = extrair_erros_de_ply(caminho_uniforme)

        if erros_adaptativo is not None and erros_uniforme is not None:
            stats_adaptativo = calcular_estatisticas(erros_adaptativo)
            stats_uniforme = calcular_estatisticas(erros_uniforme)
            
            # --- ALTERAÇÃO AQUI: Passa a nova pasta de resultados para as funções de salvamento ---
            salvar_relatorio_de_par(
                stats_adaptativo, stats_uniforme, 
                dir_resultados_analise, 
                nome_base_analise
            )
            
            plotar_e_salvar_distribuicoes(
                erros_adaptativo, erros_uniforme, 
                dir_resultados_analise, 
                nome_base_analise
            )
            
            plotar_e_salvar_comparacoes(
                erros_adaptativo, erros_uniforme, 
                stats_adaptativo, stats_uniforme,
                dir_resultados_analise, 
                nome_base_analise
            )
            # --- FIM DA ALTERAÇÃO ---
            print("\n")
            
    print(f"Análise em lote concluída! Todos os relatórios e gráficos foram salvos em '{dir_resultados_analise}'.")

if __name__ == "__main__":
    main()