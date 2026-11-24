import os
import gzip
import shutil
import glob

def extrair_arquivos():
    # Busca todos os arquivos que terminam em .gz no diretório atual
    arquivos_gz = glob.glob("*.gz")
    
    if not arquivos_gz:
        print("Nenhum arquivo .gz encontrado no diretório atual.")
        return

    print(f"Encontrados {len(arquivos_gz)} arquivos compactados. Iniciando extração e limpeza...\n")

    for arquivo_gz in arquivos_gz:
        # Remove os últimos 3 caracteres ('.gz') para definir o nome do arquivo de saída
        arquivo_atsp = arquivo_gz[:-3]
        
        # Extrai o arquivo
        with gzip.open(arquivo_gz, 'rb') as f_in:
            with open(arquivo_atsp, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
                
        print(f"[OK] Extraído: {arquivo_atsp}")
        
        # Apaga o arquivo compactado original
        os.remove(arquivo_gz)
        print(f"     Apagado: {arquivo_gz}")

    print("\nProcesso concluído com sucesso!")

if __name__ == "__main__":
    extrair_arquivos()