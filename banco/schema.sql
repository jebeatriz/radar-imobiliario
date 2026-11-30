
-- =====================================================
-- RADAR IMOBILIARIO
-- Banco de dados - Estrutura inicial
-- Versao 1.0
-- =====================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- =====================================================
-- 1. FONTES DOS ANUNCIOS
-- =====================================================

CREATE TABLE IF NOT EXISTS fontes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome VARCHAR(150) NOT NULL UNIQUE,
    url_base TEXT,
    tipo_acesso VARCHAR(50),
    ativo BOOLEAN DEFAULT TRUE,
    criado_em TIMESTAMPTZ DEFAULT NOW()
);

-- =====================================================
-- 2. TERRENOS
-- =====================================================

CREATE TABLE IF NOT EXISTS terrenos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    fonte_id UUID REFERENCES fontes(id),

    identificador_externo VARCHAR(255),
    url_anuncio TEXT NOT NULL,
    titulo TEXT NOT NULL,
    descricao TEXT,

    tipo_terreno VARCHAR(50),
    finalidade VARCHAR(100),

    endereco TEXT,
    bairro VARCHAR(150),
    municipio VARCHAR(150) NOT NULL,
    estado CHAR(2) NOT NULL,
    regiao VARCHAR(30),

    cep VARCHAR(10),

    latitude NUMERIC(10,7),
    longitude NUMERIC(10,7),

    area_m2 NUMERIC(18,2),
    area_hectares NUMERIC(18,6),

    preco NUMERIC(18,2),
    moeda CHAR(3) DEFAULT 'BRL',

    preco_m2 NUMERIC(18,4),
    preco_hectare NUMERIC(18,2),

    zoneamento TEXT,
    topografia TEXT,
    infraestrutura TEXT,

    data_publicacao DATE,
    data_coleta TIMESTAMPTZ DEFAULT NOW(),
    ultima_verificacao TIMESTAMPTZ,

    status VARCHAR(30) DEFAULT 'nao_verificado',

    hash_anuncio VARCHAR(64),

    criado_em TIMESTAMPTZ DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT chk_terreno_estado
        CHECK (estado ~ '^[A-Z]{2}$'),

    CONSTRAINT chk_area_positiva
        CHECK (area_m2 IS NULL OR area_m2 > 0),

    CONSTRAINT chk_preco_positivo
        CHECK (preco IS NULL OR preco >= 0),

    CONSTRAINT chk_coordenadas
        CHECK (
            (latitude IS NULL AND longitude IS NULL)
            OR
            (latitude BETWEEN -90 AND 90
             AND longitude BETWEEN -180 AND 180)
        ),

    CONSTRAINT chk_status
        CHECK (status IN (
            'ativo',
            'indisponivel',
            'nao_verificado'
        )),

    CONSTRAINT uq_fonte_anuncio
        UNIQUE (fonte_id, identificador_externo)
);

-- =====================================================
-- 3. HISTORICO DE PRECOS
-- =====================================================

CREATE TABLE IF NOT EXISTS historico_precos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    terreno_id UUID NOT NULL
        REFERENCES terrenos(id) ON DELETE CASCADE,

    preco_anterior NUMERIC(18,2),
    preco_atual NUMERIC(18,2),

    data_registro TIMESTAMPTZ DEFAULT NOW()
);

-- =====================================================
-- 4. FAVORITOS E OPORTUNIDADES
-- =====================================================

CREATE TABLE IF NOT EXISTS favoritos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    terreno_id UUID NOT NULL
        REFERENCES terrenos(id) ON DELETE CASCADE,

    usuario_id UUID,

    observacoes TEXT,

    criado_em TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE (terreno_id, usuario_id)
);

-- =====================================================
-- 5. INDICES PARA ACELERAR AS PESQUISAS
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_terrenos_estado
    ON terrenos(estado);

CREATE INDEX IF NOT EXISTS idx_terrenos_municipio
    ON terrenos(municipio);

CREATE INDEX IF NOT EXISTS idx_terrenos_preco
    ON terrenos(preco);

CREATE INDEX IF NOT EXISTS idx_terrenos_area
    ON terrenos(area_m2);

CREATE INDEX IF NOT EXISTS idx_terrenos_tipo
    ON terrenos(tipo_terreno);

CREATE INDEX IF NOT EXISTS idx_terrenos_status
    ON terrenos(status);

CREATE INDEX IF NOT EXISTS idx_terrenos_fonte
    ON terrenos(fonte_id);

CREATE INDEX IF NOT EXISTS idx_terrenos_coleta
    ON terrenos(data_coleta DESC);

CREATE INDEX IF NOT EXISTS idx_historico_terreno
    ON historico_precos(terreno_id);

CREATE INDEX IF NOT EXISTS idx_terrenos_localizacao
    ON terrenos(latitude, longitude);

-- =====================================================
-- 6. FONTES INICIAIS
-- =====================================================

INSERT INTO fontes (nome, url_base, tipo_acesso)
VALUES
    ('OLX', 'https://www.olx.com.br/', 'a_definir'),
    ('Viva Real', 'https://www.vivareal.com.br/', 'a_definir'),
    ('ZAP Imoveis', 'https://www.zapimoveis.com.br/', 'a_definir'),
    ('Imovelweb', 'https://www.imovelweb.com.br/', 'a_definir'),
    ('Chaves na Mao', 'https://www.chavesnamao.com.br/', 'a_definir')
ON CONFLICT (nome) DO NOTHING;

-- =====================================================
-- FIM DA ESTRUTURA INICIAL
-- =====================================================
