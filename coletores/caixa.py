"""Coletor da lista pública de imóveis da CAIXA.

Entrada: CSV oficial baixado pelo usuário.
Não faz scraping do portal nem acessa endpoints privados.
"""
from __future__ import annotations

import argparse
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DADOS = ROOT / "dados"
RAW_OUT = DADOS / "caixa_imoveis_brutos.csv"
TERRENOS_OUT = DADOS / "terrenos.csv"

COLUNAS_TERRENOS = [
    "anuncio_id", "fonte", "identificador_externo", "url_anuncio",
    "titulo", "descricao", "tipo_terreno", "finalidade", "municipio",
    "estado", "regiao", "bairro", "endereco", "cep", "latitude",
    "longitude", "area_m2", "area_hectares", "preco_brl", "preco_m2",
    "data_publicacao", "data_coleta", "ultima_verificacao",
    "status_anuncio", "observacoes"
]

COLUNAS_ORIGEM = [
    "identificador_externo", "estado", "municipio", "bairro", "endereco",
    "preco_brl", "avaliacao_brl", "desconto_percentual", "financiamento",
    "descricao_original", "modalidade_venda", "url_anuncio",
    "tipo_imovel", "area_terreno_m2", "data_coleta", "fonte_arquivo"
]


def normalizar(valor: object) -> str:
    texto = "" if pd.isna(valor) else str(valor)
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c)).strip()


def numero_br(valor: object) -> float | None:
    """Converte valores monetários no padrão brasileiro: 116.960,61."""
    if pd.isna(valor) or str(valor).strip() == "":
        return None
    texto = str(valor).strip().replace("R$", "").replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def numero_decimal_ponto(valor: object) -> float | None:
    """Converte campos da CAIXA que usam ponto decimal: 42.24 ou 585.00."""
    if pd.isna(valor) or str(valor).strip() == "":
        return None
    texto = str(valor).strip().replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def extrair_area(descricao: str) -> float | None:
    padrao = re.search(
        r"([\d.]+(?:,\d+)?)\s*de\s*area\s*do\s*terreno",
        normalizar(descricao),
        flags=re.IGNORECASE,
    )
    if not padrao:
        return None
    return numero_decimal_ponto(padrao.group(1))


def ler_lista(caminho: Path) -> pd.DataFrame:
    """O pandas ignora a primeira linha vazia; o cabeçalho fica no índice 1."""
    erros = []
    for encoding in ("cp1252", "latin1", "utf-8-sig"):
        try:
            df = pd.read_csv(caminho, sep=";", header=1, encoding=encoding, dtype=str)
            break
        except UnicodeDecodeError as exc:
            erros.append(str(exc))
    else:
        raise ValueError("Não foi possível identificar a codificação do CSV: " + "; ".join(erros))

    df.columns = [str(c).strip() for c in df.columns]
    mapa = {
        "N° do imóvel": "identificador_externo",
        "Nº do imóvel": "identificador_externo",
        "UF": "estado",
        "Cidade": "municipio",
        "Bairro": "bairro",
        "Endereço": "endereco",
        "Preço": "preco",
        "Valor de avaliação": "avaliacao",
        "Desconto": "desconto",
        "Financiamento": "financiamento",
        "Descrição": "descricao",
        "Modalidade de venda": "modalidade",
        "Link de acesso": "url",
    }
    df = df.rename(columns=mapa)
    obrigatorias = ["identificador_externo", "estado", "municipio", "preco", "descricao", "url"]
    faltantes = [c for c in obrigatorias if c not in df.columns]
    if faltantes:
        raise ValueError(
            "Formato de CSV não reconhecido. Colunas ausentes: " + ", ".join(faltantes)
        )
    return df.fillna("")


def normalizar_lista(df: pd.DataFrame, nome_arquivo: str) -> pd.DataFrame:
    agora = datetime.now(timezone.utc).isoformat()
    linhas = []
    for _, row in df.iterrows():
        descricao = str(row.get("descricao", "")).strip()
        descricao_norm = normalizar(descricao).lower()
        if descricao_norm.startswith("terreno"):
            tipo = "Terreno"
        elif descricao_norm.startswith("imovel rural"):
            tipo = "Imóvel rural"
        else:
            tipo = descricao.split(",", 1)[0].strip()

        area = extrair_area(descricao)
        linhas.append({
            "identificador_externo": str(row.get("identificador_externo", "")).strip(),
            "estado": str(row.get("estado", "")).strip().upper(),
            "municipio": str(row.get("municipio", "")).strip(),
            "bairro": str(row.get("bairro", "")).strip(),
            "endereco": str(row.get("endereco", "")).strip(),
            "preco_brl": numero_br(row.get("preco")),
            "avaliacao_brl": numero_br(row.get("avaliacao")),
            "desconto_percentual": numero_decimal_ponto(row.get("desconto")),
            "financiamento": str(row.get("financiamento", "")).strip(),
            "descricao_original": descricao,
            "modalidade_venda": str(row.get("modalidade", "")).strip(),
            "url_anuncio": str(row.get("url", "")).strip(),
            "tipo_imovel": tipo,
            "area_terreno_m2": area,
            "data_coleta": agora,
            "fonte_arquivo": nome_arquivo,
        })
    return pd.DataFrame(linhas, columns=COLUNAS_ORIGEM)


def converter_para_terrenos(df: pd.DataFrame) -> pd.DataFrame:
    elegiveis = df[df["tipo_imovel"].isin(["Terreno", "Imóvel rural"])].copy()
    saida = []
    agora = datetime.now(timezone.utc).isoformat()
    for _, row in elegiveis.iterrows():
        area = row["area_terreno_m2"]
        preco = row["preco_brl"]
        saida.append({
            "anuncio_id": f"CAIXA-{row['identificador_externo']}",
            "fonte": "CAIXA",
            "identificador_externo": row["identificador_externo"],
            "url_anuncio": row["url_anuncio"],
            "titulo": f"{row['tipo_imovel']} - {row['municipio']}/{row['estado']}",
            "descricao": row["descricao_original"],
            "tipo_terreno": row["tipo_imovel"],
            "finalidade": "Venda",
            "municipio": row["municipio"],
            "estado": row["estado"],
            "regiao": "",
            "bairro": row["bairro"],
            "endereco": row["endereco"],
            "cep": "",
            "latitude": "",
            "longitude": "",
            "area_m2": area if pd.notna(area) else "",
            "area_hectares": round(float(area) / 10000, 6) if pd.notna(area) else "",
            "preco_brl": preco if pd.notna(preco) else "",
            "preco_m2": round(float(preco) / float(area), 2)
                if pd.notna(preco) and pd.notna(area) and float(area) > 0 else "",
            "data_publicacao": "",
            "data_coleta": agora,
            "ultima_verificacao": agora,
            "status_anuncio": "listado_na_fonte",
            "observacoes": (
                f"Modalidade: {row['modalidade_venda']}. "
                f"Avaliação: {row['avaliacao_brl']}. "
                f"Desconto informado: {row['desconto_percentual']}%."
            ),
        })
    return pd.DataFrame(saida, columns=COLUNAS_TERRENOS)


def salvar_sem_perder_historico(novos: pd.DataFrame, destino: Path, chave: list[str]) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        antigos = pd.read_csv(destino, dtype=str).fillna("")
        for col in novos.columns:
            if col not in antigos.columns:
                antigos[col] = ""
        combinados = pd.concat([antigos[novos.columns], novos], ignore_index=True)
    else:
        combinados = novos.copy()
    combinados = combinados.drop_duplicates(subset=chave, keep="last")
    combinados.to_csv(destino, index=False, encoding="utf-8-sig")


def executar(arquivo: str | Path) -> dict[str, int]:
    caminho = Path(arquivo)
    if not caminho.is_absolute():
        caminho = ROOT / caminho
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {caminho}")

    original = ler_lista(caminho)
    normalizados = normalizar_lista(original, caminho.name)
    terrenos = converter_para_terrenos(normalizados)

    salvar_sem_perder_historico(normalizados, RAW_OUT, ["identificador_externo"])
    salvar_sem_perder_historico(terrenos, TERRENOS_OUT, ["fonte", "identificador_externo"])

    return {
        "imoveis_lidos": len(original),
        "terrenos_e_rurais": len(terrenos),
        "outros_imoveis": len(original) - len(terrenos),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Importa e padroniza a lista oficial de imóveis da CAIXA."
    )
    parser.add_argument("arquivo", help="Caminho do CSV baixado no portal da CAIXA.")
    args = parser.parse_args()
    resultado = executar(args.arquivo)
    print("Importação concluída.")
    for chave, valor in resultado.items():
        print(f"{chave}: {valor}")
    print(f"Base de origem: {RAW_OUT}")
    print(f"Base de terrenos: {TERRENOS_OUT}")


if __name__ == "__main__":
    main()
