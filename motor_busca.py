"""
RADAR IMOBILIARIO
Motor central de pesquisas.

Responsabilidades:
- Ler configuracoes de busca em CSV.
- Validar e normalizar criterios.
- Gerar consultas estruturadas para conectores.
- Consolidar resultados normalizados em CSV.

Este modulo NAO coleta anuncios sozinho. Cada fonte precisa de um
conector com acesso permitido aos seus dados. Conectores ainda nao
implementados sao sinalizados, sem inventar resultados.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parent
ARQUIVO_CONFIG = ROOT / "dados" / "configuracao_busca.csv"
ARQUIVO_TERRENOS = ROOT / "dados" / "terrenos.csv"
ARQUIVO_FONTES = ROOT / "dados" / "fontes.csv"

COLUNAS_CONFIG = [
    "busca_id", "ativo", "estado", "municipio", "finalidade",
    "classificacao", "area_min_m2", "area_max_m2",
    "preco_min_brl", "preco_max_brl", "palavras_chave",
    "fontes", "frequencia_dias", "observacoes"
]

COLUNAS_TERRENOS = [
    "anuncio_id", "fonte", "identificador_externo", "url_anuncio",
    "titulo", "descricao", "tipo_terreno", "finalidade", "municipio",
    "estado", "regiao", "bairro", "endereco", "cep", "latitude",
    "longitude", "area_m2", "area_hectares", "preco_brl", "preco_m2",
    "data_publicacao", "data_coleta", "ultima_verificacao",
    "status_anuncio", "observacoes"
]

CATEGORIAS_VALIDAS = {
    "rural", "industrial", "comercial", "urbano", "residencial",
    "misto", "nao_informado"
}


def normalizar_texto(valor: Any) -> str:
    """Remove acentos, espaços duplicados e padroniza texto."""
    if pd.isna(valor):
        return ""
    texto = unicodedata.normalize("NFKD", str(valor))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto).strip()


def converter_numero(valor: Any, campo: str, busca_id: str) -> float | None:
    """Converte campos numéricos vazios para None e valida números."""
    if valor is None or pd.isna(valor) or str(valor).strip() == "":
        return None
    try:
        numero = float(str(valor).replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError(
            f"Busca {busca_id}: valor inválido em {campo}: {valor!r}"
        )
    if numero < 0:
        raise ValueError(
            f"Busca {busca_id}: {campo} não pode ser negativo."
        )
    return numero


def valor_ativo(valor: Any) -> bool:
    return normalizar_texto(valor).lower() in {
        "1", "true", "sim", "s", "yes", "ativo"
    }


def carregar_configuracoes() -> pd.DataFrame:
    """Carrega e valida as pesquisas configuradas pelo usuário."""
    if not ARQUIVO_CONFIG.exists():
        raise FileNotFoundError(
            f"Arquivo de configuração não encontrado: {ARQUIVO_CONFIG}"
        )

    df = pd.read_csv(ARQUIVO_CONFIG, dtype=str).fillna("")
    faltantes = [c for c in COLUNAS_CONFIG if c not in df.columns]
    if faltantes:
        raise ValueError(
            "Colunas ausentes em configuracao_busca.csv: "
            + ", ".join(faltantes)
        )

    df = df[COLUNAS_CONFIG].copy()
    df = df[df["ativo"].apply(valor_ativo)].copy()

    configuracoes = []

    for _, linha in df.iterrows():
        busca_id = str(linha["busca_id"]).strip()
        if not busca_id:
            raise ValueError("Toda pesquisa ativa precisa de busca_id.")

        estado = normalizar_texto(linha["estado"]).upper()
        municipio = normalizar_texto(linha["municipio"])
        classificacao = normalizar_texto(
            linha["classificacao"]
        ).lower().replace("á", "a")

        if not estado or len(estado) != 2:
            raise ValueError(
                f"Busca {busca_id}: informe a UF com duas letras."
            )
        if not municipio:
            raise ValueError(
                f"Busca {busca_id}: informe pelo menos um município."
            )
        if classificacao and classificacao not in CATEGORIAS_VALIDAS:
            raise ValueError(
                f"Busca {busca_id}: classificação '{classificacao}' "
                f"não reconhecida. Opções: {', '.join(sorted(CATEGORIAS_VALIDAS))}."
            )

        area_min = converter_numero(
            linha["area_min_m2"], "area_min_m2", busca_id
        )
        area_max = converter_numero(
            linha["area_max_m2"], "area_max_m2", busca_id
        )
        preco_min = converter_numero(
            linha["preco_min_brl"], "preco_min_brl", busca_id
        )
        preco_max = converter_numero(
            linha["preco_max_brl"], "preco_max_brl", busca_id
        )

        if area_min is not None and area_max is not None and area_max < area_min:
            raise ValueError(
                f"Busca {busca_id}: área máxima menor que a área mínima."
            )
        if preco_min is not None and preco_max is not None and preco_max < preco_min:
            raise ValueError(
                f"Busca {busca_id}: preço máximo menor que o preço mínimo."
            )

        fontes = [
            normalizar_texto(x)
            for x in str(linha["fontes"]).split(";")
            if normalizar_texto(x)
        ]

        configuracoes.append({
            "busca_id": busca_id,
            "estado": estado,
            "municipio": municipio,
            "finalidade": normalizar_texto(linha["finalidade"]) or "venda",
            "classificacao": classificacao or "nao_informado",
            "area_min_m2": area_min,
            "area_max_m2": area_max,
            "preco_min_brl": preco_min,
            "preco_max_brl": preco_max,
            "palavras_chave": normalizar_texto(linha["palavras_chave"]),
            "fontes": fontes,
            "frequencia_dias": converter_numero(
                linha["frequencia_dias"], "frequencia_dias", busca_id
            ),
            "observacoes": normalizar_texto(linha["observacoes"]),
        })

    return pd.DataFrame(configuracoes)


def montar_consulta(config: dict[str, Any]) -> str:
    """Gera uma consulta textual para o conector da fonte."""
    termos = [
        "terreno",
        config["finalidade"],
        config["municipio"],
        config["estado"],
    ]

    sinonimos = {
        "rural": "rural sítio fazenda gleba",
        "industrial": "industrial área industrial distrito industrial",
        "comercial": "comercial área comercial",
        "urbano": "urbano lote terreno urbano",
        "residencial": "residencial lote",
        "misto": "uso misto",
        "nao_informado": "",
    }

    complemento = sinonimos.get(config["classificacao"], "")
    if complemento:
        termos.append(complemento)

    if config["area_min_m2"] is not None:
        hectares = config["area_min_m2"] / 10000
        termos.append(f"área mínima {config['area_min_m2']:g} m² ({hectares:g} ha)")

    if config["area_max_m2"] is not None:
        termos.append(f"área máxima {config['area_max_m2']:g} m²")

    if config["preco_min_brl"] is not None:
        termos.append(f"preço mínimo R$ {config['preco_min_brl']:g}")

    if config["preco_max_brl"] is not None:
        termos.append(f"preço máximo R$ {config['preco_max_brl']:g}")

    if config["palavras_chave"]:
        termos.append(config["palavras_chave"])

    return " ".join(t for t in termos if t)


def gerar_plano_busca(configuracoes: pd.DataFrame) -> list[dict[str, Any]]:
    """
    Cria tarefas para os conectores. Não acessa sites nem simula resultados.
    Cada tarefa poderá ser executada por um conector específico.
    """
    tarefas = []

    for config in configuracoes.to_dict(orient="records"):
        fontes = config["fontes"]
        if not fontes:
            tarefas.append({
                "busca_id": config["busca_id"],
                "fonte": "",
                "consulta": montar_consulta(config),
                "status": "sem_fonte_configurada",
            })
            continue

        for fonte in fontes:
            tarefas.append({
                "busca_id": config["busca_id"],
                "fonte": fonte,
                "consulta": montar_consulta(config),
                "criterios": config,
                "status": "aguardando_conector",
            })

    return tarefas


def carregar_base_terrenos() -> pd.DataFrame:
    """Abre a base existente ou cria uma base vazia com o esquema oficial."""
    if ARQUIVO_TERRENOS.exists():
        df = pd.read_csv(ARQUIVO_TERRENOS, dtype=str).fillna("")
        for coluna in COLUNAS_TERRENOS:
            if coluna not in df.columns:
                df[coluna] = ""
        return df[COLUNAS_TERRENOS]

    return pd.DataFrame(columns=COLUNAS_TERRENOS)


def consolidar_resultados(registros: list[dict[str, Any]]) -> int:
    """
    Acrescenta registros recebidos de conectores implementados.
    Deduplica por URL e, quando disponível, por fonte + identificador.
    """
    if not registros:
        return 0

    existentes = carregar_base_terrenos()
    novos = pd.DataFrame(registros)

    for coluna in COLUNAS_TERRENOS:
        if coluna not in novos.columns:
            novos[coluna] = ""

    novos = novos[COLUNAS_TERRENOS].fillna("")
    novos["data_coleta"] = novos["data_coleta"].replace(
        "", datetime.now(timezone.utc).isoformat()
    )

    combinado = pd.concat([existentes, novos], ignore_index=True)
    combinado["url_anuncio"] = combinado["url_anuncio"].astype(str).str.strip()

    combinado = combinado.drop_duplicates(
        subset=["url_anuncio"], keep="last"
    )

    com_id = combinado["identificador_externo"].astype(str).str.strip() != ""
    parte_com_id = combinado[com_id].drop_duplicates(
        subset=["fonte", "identificador_externo"], keep="last"
    )
    parte_sem_id = combinado[~com_id]

    final = pd.concat([parte_com_id, parte_sem_id], ignore_index=True)
    final.to_csv(ARQUIVO_TERRENOS, index=False, encoding="utf-8-sig")

    return len(final) - len(existentes)


def executar_planejamento() -> list[dict[str, Any]]:
    """Executa validação e planejamento das pesquisas ativas."""
    configuracoes = carregar_configuracoes()
    return gerar_plano_busca(configuracoes)


if __name__ == "__main__":
    try:
        tarefas = executar_planejamento()
        print(f"Pesquisas ativas: {len(set(t['busca_id'] for t in tarefas))}")
        print(f"Tarefas de conectores: {len(tarefas)}")

        for tarefa in tarefas:
            print(
                f"[{tarefa['status']}] "
                f"Busca {tarefa['busca_id']} | "
                f"{tarefa['fonte'] or 'sem fonte'} | "
                f"{tarefa['consulta']}"
            )

        if not tarefas:
            print(
                "Nenhuma pesquisa ativa. Cadastre ao menos uma linha "
                "com ativo=sim em dados/configuracao_busca.csv."
            )

    except Exception as erro:
        raise SystemExit(f"Erro no motor de busca: {erro}")
