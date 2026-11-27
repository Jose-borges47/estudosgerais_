import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import statsmodels.api as sm
 
# ============================================================
# LEITURA DA PLANILHA
# ============================================================
 
arquivo = "./Regressaolinear/PLANILHA3.xlsx"   # ajuste o caminho se necessário
 
df = pd.read_excel(arquivo, sheet_name="Dados")
 
# ============================================================
# CONFIGURAÇÃO DAS COLUNAS
# ============================================================
 
COLUNA_ANO = "Ano"
COLUNA_MUNICIPIO_ID = "Código Município Completo"
COLUNA_EFG = "EFG"
COLUNA_PIB = "PIB Nominal do Ano (Mil R$)"
COLUNA_POP = "População"
COLUNA_DESASTRE_TXT = "Desastre"
COLUNA_STATUS_DESASTRE = "Teve Desastre?"
 
 
def limpar_numero(serie):
    """Converte texto no formato BR (ponto=milhar, vírgula=decimal) para número."""
    serie_limpa = (
        serie.astype(str)
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(serie_limpa, errors="coerce")
 
 
df[COLUNA_PIB] = limpar_numero(df[COLUNA_PIB])
df[COLUNA_EFG] = limpar_numero(df[COLUNA_EFG])
df[COLUNA_POP] = pd.to_numeric(df[COLUNA_POP], errors="coerce")
 
# ============================================================
# VARIÁVEL DESASTRE (ORIGINAL) x DESASTRE "NATURAL"
# ============================================================
# ATENÇÃO — PONTO CRÍTICO DO MODELO:
#
# A coluna "Desastre" registra, no ano de 2020, "DOENÇAS
# INFECCIOSAS VIRAIS" (ou seja, a pandemia de COVID-19) para
# PRATICAMENTE TODOS os municípios. Isso faz com que a dummy
# "Teve Desastre?" seja quase igual a "o ano é 2020?" — ela não
# está medindo especificamente desastres climáticos/geológicos
# locais (seca, enchente, temporal etc.), e sim se confundindo
# com um choque nacional (a pandemia) que afetou o emprego em
# todos os municípios ao mesmo tempo, tenha ou não havido
# desastre natural local.
#
# É exatamente esse o problema que faz ficar impossível dizer
# se o efeito estimado é um "impacto real" do desastre ou
# apenas o efeito genérico do ano de 2020 (COVID) aparecendo
# disfarçado de "desastre".
#
# Por isso criamos DUAS variáveis:
#   DESASTRE_TOTAL   -> como estava (inclui doenças infecciosas)
#   DESASTRE_NATURAL -> exclui "doenças infecciosas" da conta,
#                       isolando desastres climáticos/geológicos
# ============================================================
 
df["DESASTRE_TOTAL"] = (
    df[COLUNA_STATUS_DESASTRE] == "Com desastre"
).astype(int)
 
 
def eh_desastre_natural(texto):
    if pd.isna(texto):
        return 0
    texto = str(texto)
    if "Não teve desastres" in texto:
        return 0
    causas = [c.strip() for c in texto.split("/")]
    causas_naturais = [c for c in causas if "DOENÇAS INFECCIOSAS" not in c]
    return 1 if len(causas_naturais) > 0 else 0
 
 
df["DESASTRE_NATURAL"] = df[COLUNA_DESASTRE_TXT].apply(eh_desastre_natural)
 
# ============================================================
# DIAGNÓSTICO: % de municípios "com desastre" por ano
# ============================================================
 
print("\n")
print("=" * 70)
print("DIAGNÓSTICO — PROPORÇÃO DE MUNICÍPIOS 'COM DESASTRE' POR ANO")
print("=" * 70)
diagnostico = df.groupby(COLUNA_ANO)[["DESASTRE_TOTAL", "DESASTRE_NATURAL"]].mean()
diagnostico.columns = ["% Com desastre (original)", "% Com desastre natural (sem pandemia)"]
print("\n", (diagnostico * 100).round(1))
print(
    "\nRepare como 'DESASTRE_TOTAL' bate perto de 100% em 2020: é a pandemia "
    "sendo contada como desastre em quase todo município, não um evento local. "
    "'DESASTRE_NATURAL' varia de forma muito mais equilibrada entre os anos, "
    "e por isso é a variável mais confiável para medir o efeito de desastres "
    "climáticos/geológicos propriamente ditos."
)
 
# ============================================================
# REMOVER DADOS AUSENTES
# ============================================================
 
dados = df[
    [
        COLUNA_ANO,
        COLUNA_MUNICIPIO_ID,
        COLUNA_EFG,
        COLUNA_PIB,
        COLUNA_POP,
        "DESASTRE_TOTAL",
        "DESASTRE_NATURAL",
    ]
].dropna()
dados = dados[dados[COLUNA_POP] > 0].copy()
 
# ============================================================
# VARIÁVEIS PER CAPITA (modelo pedido pelo professor)
# ============================================================
# EFG_pc = EFG / População
# PIB_pc = PIB / População
 
dados["EFG_pc"] = dados[COLUNA_EFG] / dados[COLUNA_POP]
dados["PIB_pc"] = dados[COLUNA_PIB] / dados[COLUNA_POP]
 
n_obs = len(dados)
n_municipios = dados[COLUNA_MUNICIPIO_ID].nunique()
print(f"\nObservações válidas: {n_obs}  |  Municípios distintos: {n_municipios}  |  Anos: {sorted(dados[COLUNA_ANO].unique())}")
 
 
def resumir_modelo(nome, resultado, variavel_desastre):
    print("\n" + "-" * 70)
    print(nome)
    print("-" * 70)
    coef = resultado.params[variavel_desastre]
    p = resultado.pvalues[variavel_desastre]
    print(f"Coeficiente de {variavel_desastre}: {coef:.6f}   (p-valor = {p:.4f})")
    print(f"R²: {resultado.rsquared:.6f}")
    if p < 0.05:
        print("-> Estatisticamente significativo a 5%.")
    else:
        print("-> NÃO significativo a 5% (não dá para afirmar que há efeito real).")
 
 
# ============================================================
# ============================================================
# MODELO 1 — "MODELO ESTRELA" PEDIDO PELO PROFESSOR (Pooled OLS)
# ============================================================
#
# EFG_pc = β0 + β1·DESASTRE + β2·PIB_pc + ε
#
# Este é o modelo exatamente como veio no bilhete: todos os
# municípios/anos empilhados numa regressão só (Pooled OLS),
# sem distinguir ano nem controlar diferenças permanentes entre
# municípios.
# ============================================================
 
X1 = sm.add_constant(dados[["DESASTRE_TOTAL", "PIB_pc"]])
modelo1 = sm.OLS(dados["EFG_pc"], X1).fit()
 
print("\n")
print("=" * 70)
print("MODELO 1 — MODELO ESTRELA (Pooled OLS, como pedido no bilhete)")
print("=" * 70)
print("\nEFG_pc = β0 + β1(DESASTRE) + β2(PIB_pc) + erro\n")
print(modelo1.summary())
resumir_modelo("MODELO 1 — Pooled OLS simples", modelo1, "DESASTRE_TOTAL")
 
print(
    "\n>>> Problema: como visto no diagnóstico acima, DESASTRE aqui está "
    "contaminado pelo efeito do ano de 2020 (COVID). Esse modelo sozinho "
    "não consegue separar 'efeito do desastre' de 'efeito de ser 2020', "
    "por isso o resultado não é confiável para dizer se há impacto real."
)
 
 
# ============================================================
# MODELO 2 — Pooled OLS + EFEITOS FIXOS DE ANO
# ============================================================
# Adicionamos dummies de ano (2021 e 2022, com 2020 como base)
# para neutralizar o choque nacional da pandemia e de outros
# fatores macroeconômicos que mudam ano a ano igualmente para
# todo mundo.
# ============================================================
 
ano_dummies = pd.get_dummies(dados[COLUNA_ANO], prefix="ANO", drop_first=True).astype(float)
dados_m2 = pd.concat([dados, ano_dummies], axis=1)
 
colunas_x2 = ["DESASTRE_TOTAL", "PIB_pc"] + list(ano_dummies.columns)
X2 = sm.add_constant(dados_m2[colunas_x2])
modelo2 = sm.OLS(dados_m2["EFG_pc"], X2).fit()
 
print("\n")
print("=" * 70)
print("MODELO 2 — POOLED OLS + EFEITOS FIXOS DE ANO")
print("=" * 70)
print("\nEFG_pc = β0 + β1(DESASTRE) + β2(PIB_pc) + Σ γ_ano(ANO) + erro\n")
print(modelo2.summary())
resumir_modelo("MODELO 2 — controlando efeito do ano", modelo2, "DESASTRE_TOTAL")
 
 
# ============================================================
# MODELO 3 — Pooled OLS + Ano FE, usando DESASTRE_NATURAL
# ============================================================
# Trocamos a variável de desastre pela versão que exclui a
# pandemia, isolando desastres climáticos/geológicos locais.
# ============================================================
 
colunas_x3 = ["DESASTRE_NATURAL", "PIB_pc"] + list(ano_dummies.columns)
X3 = sm.add_constant(dados_m2[colunas_x3])
modelo3 = sm.OLS(dados_m2["EFG_pc"], X3).fit()
 
print("\n")
print("=" * 70)
print("MODELO 3 — POOLED OLS + ANO FE, COM DESASTRE_NATURAL (sem pandemia)")
print("=" * 70)
print("\nEFG_pc = β0 + β1(DESASTRE_NATURAL) + β2(PIB_pc) + Σ γ_ano(ANO) + erro\n")
print(modelo3.summary())
resumir_modelo("MODELO 3 — desastre natural + efeito do ano", modelo3, "DESASTRE_NATURAL")
 
 
# ============================================================
# MODELO 4 — EFEITOS FIXOS DE MUNICÍPIO + ANO (painel completo)
# ============================================================
# Este é o modelo mais robusto para falar em "impacto real":
# ao remover a média histórica de cada município (estimador
# "within"), comparamos o MESMO município em anos com e sem
# desastre, controlando também o ano. Isso neutraliza tanto
# diferenças permanentes entre cidades (ex.: cidade turística x
# agrícola) quanto choques nacionais (ex.: COVID).
# ============================================================
 
grupo = dados.groupby(COLUNA_MUNICIPIO_ID)
dados["EFG_pc_dm"] = dados["EFG_pc"] - grupo["EFG_pc"].transform("mean")
dados["PIB_pc_dm"] = dados["PIB_pc"] - grupo["PIB_pc"].transform("mean")
dados["DESASTRE_NATURAL_dm"] = dados["DESASTRE_NATURAL"] - grupo["DESASTRE_NATURAL"].transform("mean")
 
colunas_x4 = ["DESASTRE_NATURAL_dm", "PIB_pc_dm"] + list(ano_dummies.columns)
dados_m4 = pd.concat([dados, ano_dummies], axis=1)
X4 = sm.add_constant(dados_m4[colunas_x4])
modelo4 = sm.OLS(dados_m4["EFG_pc_dm"], X4).fit()
 
print("\n")
print("=" * 70)
print("MODELO 4 — EFEITOS FIXOS DE MUNICÍPIO + ANO (painel completo)")
print("=" * 70)
print(
    "\nEFG_pc (dentro do município) = β0 + β1(DESASTRE_NATURAL, dentro do "
    "município) + β2(PIB_pc, dentro do município) + Σ γ_ano(ANO) + erro\n"
)
print(modelo4.summary())
resumir_modelo("MODELO 4 — efeitos fixos de município + ano", modelo4, "DESASTRE_NATURAL_dm")
 
n_municipios_com_variacao = (grupo["DESASTRE_NATURAL"].std() > 0).sum()
print(
    f"\nDos {n_municipios} municípios, {n_municipios_com_variacao} tiveram "
    f"variação em DESASTRE_NATURAL ao longo dos anos (só eles contribuem "
    f"para identificar o efeito nesse modelo — municípios que nunca tiveram "
    f"ou sempre tiveram desastre não ajudam a estimar o coeficiente)."
)
 
 
# ============================================================
# ============================================================
# QUADRO-RESUMO — COMPARAÇÃO DOS 4 MODELOS
# ============================================================
 
print("\n")
print("=" * 70)
print("QUADRO-RESUMO — EFEITO DO DESASTRE EM CADA ESPECIFICAÇÃO")
print("=" * 70)
 
resumo = pd.DataFrame(
    {
        "Modelo": [
            "1. Pooled OLS (modelo estrela)",
            "2. Pooled OLS + Ano FE",
            "3. Pooled OLS + Ano FE (desastre natural)",
            "4. Município FE + Ano FE (desastre natural)",
        ],
        "Coef. Desastre": [
            modelo1.params["DESASTRE_TOTAL"],
            modelo2.params["DESASTRE_TOTAL"],
            modelo3.params["DESASTRE_NATURAL"],
            modelo4.params["DESASTRE_NATURAL_dm"],
        ],
        "p-valor": [
            modelo1.pvalues["DESASTRE_TOTAL"],
            modelo2.pvalues["DESASTRE_TOTAL"],
            modelo3.pvalues["DESASTRE_NATURAL"],
            modelo4.pvalues["DESASTRE_NATURAL_dm"],
        ],
        "R²": [
            modelo1.rsquared,
            modelo2.rsquared,
            modelo3.rsquared,
            modelo4.rsquared,
        ],
    }
)
 
# ------------------------------------------------------------
# VARIAÇÃO PERCENTUAL DO EFEITO DO DESASTRE
# ------------------------------------------------------------
# O coeficiente (β) de uma regressão MQO já vem na unidade
# original da variável dependente (EFG por habitante), não em
# percentual. Para expressar o efeito como variação percentual,
# comparamos o coeficiente com a média de referência do EFG_pc:
#
#     Variação % = (coeficiente do desastre / EFG_pc médio) × 100
#
# Para os Modelos 1, 2 e 4 usamos a média geral do EFG_pc como
# referência. Para o Modelo 3 (que já isola o desastre natural,
# sem efeitos fixos de município) usamos a média do EFG_pc nos
# municípios/anos SEM desastre natural como "linha de base" de
# comparação.
 
media_geral_efg_pc = dados["EFG_pc"].mean()
media_sem_desastre_natural = dados.loc[dados["DESASTRE_NATURAL"] == 0, "EFG_pc"].mean()
 
referencias = [
    media_geral_efg_pc,
    media_geral_efg_pc,
    media_sem_desastre_natural,
    media_geral_efg_pc,
]
resumo["EFG_pc de referência"] = referencias
resumo["Variação % do desastre"] = (
    resumo["Coef. Desastre"] / resumo["EFG_pc de referência"] * 100
)
 
print("\n", resumo.to_string(index=False))
 
print(
    "\nConclusão sugerida para o relatório: o Modelo 1 (o pedido literal do "
    "bilhete) não é confiável isoladamente porque a variável de desastre "
    "está contaminada pelo ano da pandemia. Os Modelos 2 a 4 mostram como "
    "o resultado muda ao remover essa contaminação — o Modelo 4 é a "
    "estimativa mais defensável de um 'impacto real' do desastre, pois "
    "compara o mesmo município ao longo do tempo."
)
 
 
# ============================================================
# GRÁFICO — coeficiente do desastre por especificação
# ============================================================
 
plt.figure(figsize=(9, 5))
plt.bar(resumo["Modelo"], resumo["Variação % do desastre"])
plt.xticks(rotation=20, ha="right")
plt.ylabel("Variação % do EFG per capita associada ao desastre")
plt.title("Como a estimativa do efeito do desastre (em %) muda por especificação")
plt.tight_layout()
plt.savefig("grafico_comparacao_modelos.png", dpi=150)
plt.show()