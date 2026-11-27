import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
 
# ============================================================
# LEITURA DA PLANILHA
# ============================================================
 
arquivo = "./Regressaolinear/PLANILHA4.xlsx"   # ajuste o caminho se necessário
 
df = pd.read_excel(
    arquivo,
    sheet_name="Dados"
)
# OBS: a aba "Dados" já traz a coluna "População" alinhada por
# município/ano. A aba "População" (formato largo, uma coluna
# por ano) é só a fonte original — não precisa fazer merge.
 
# ============================================================
# CONFIGURAÇÃO DAS COLUNAS
# ============================================================
 
COLUNA_EFG = "EFG"
COLUNA_PIB = "PIB Nominal do Ano (Mil R$)"
COLUNA_POP = "População"
COLUNA_STATUS = "Teve Desastre?"
 
 
def limpar_numero(serie):
    """
    Converte colunas numéricas que vêm como texto no formato
    brasileiro (ponto = separador de milhar, vírgula = decimal).
 
    Ex.: "5.227.364" -> 5227364.0
         "1.342"      -> 1342.0   (e não 1.342!)
    """
    serie_limpa = (
        serie.astype(str)
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(serie_limpa, errors="coerce")
 
 
# ============================================================
# LIMPEZA DO PIB, DO EFG E DA POPULAÇÃO
# ============================================================
# O EFG está no mesmo formato de texto do PIB (ponto de milhar),
# então recebe a MESMA limpeza. A População já vem numérica na
# planilha, então só garantimos o tipo com pd.to_numeric.
 
df[COLUNA_PIB] = limpar_numero(df[COLUNA_PIB])
df[COLUNA_EFG] = limpar_numero(df[COLUNA_EFG])
df[COLUNA_POP] = pd.to_numeric(df[COLUNA_POP], errors="coerce")
 
# ============================================================
# CRIAÇÃO DA VARIÁVEL DESASTRE
# ============================================================
 
df["DESASTRE"] = (
    df[COLUNA_STATUS] == "Com desastre"
).astype(int)
 
# ============================================================
# REMOVER DADOS AUSENTES / POPULAÇÃO INVÁLIDA
# ============================================================
 
dados = df[
    [
        COLUNA_EFG,
        COLUNA_PIB,
        COLUNA_POP,
        "DESASTRE"
    ]
].dropna()
 
dados = dados[dados[COLUNA_POP] > 0]  # remove população zerada/negativa
 
# ============================================================
# VARIÁVEIS PER CAPITA
# ============================================================
# Cidades grandes (ex.: capitais) têm PIB e EFG muito maiores em
# valor absoluto, o que "puxa" médias e coeficientes de regressão
# para cima e mascara o efeito real. Normalizando pela população,
# colocamos município pequeno e grande na mesma escala.
 
dados["PIB_PC"] = (
    dados[COLUNA_PIB] * 1000 / dados[COLUNA_POP]
)  # PIB per capita, em R$ por habitante
 
dados["EFG_MIL_HAB"] = (
    dados[COLUNA_EFG] / dados[COLUNA_POP] * 1000
)  # EFG a cada 1.000 habitantes
 
n_total = len(df)
n_validos = len(dados)
 
print("\n")
print("=" * 70)
print("RESUMO DA BASE DE DADOS")
print("=" * 70)
print(f"\nRegistros totais na planilha: {n_total}")
print(f"Registros válidos após limpeza: {n_validos}")
print(f"Com desastre: {int(dados['DESASTRE'].sum())}  |  Sem desastre: {int((dados['DESASTRE'] == 0).sum())}")
print(f"População mínima: {dados[COLUNA_POP].min():,.0f}  |  máxima: {dados[COLUNA_POP].max():,.0f}")
 
 
# ============================================================
# ============================================================
# 1. REGRESSÃO LINEAR SIMPLES — NÍVEL BRUTO (para comparação)
# ============================================================
#
# EFG = β0 + β1 PIB + ε
#
# Mantida apenas como referência, para mostrar o quanto o
# resultado muda quando NÃO controlamos o tamanho da cidade.
# ============================================================
 
X_bruto = sm.add_constant(dados[[COLUNA_PIB]])
modelo_bruto = sm.OLS(dados[COLUNA_EFG], X_bruto).fit()
 
print("\n")
print("=" * 70)
print("1. REGRESSÃO LINEAR SIMPLES — NÍVEL BRUTO (referência)")
print("=" * 70)
print("\nModelo: EFG = β0 + β1(PIB) + erro\n")
print(f"R² (nível bruto, sem controlar população): {modelo_bruto.rsquared:.4f}")
print("(guardado apenas para comparar com a versão per capita abaixo)")
 
 
# ============================================================
# 2. REGRESSÃO LINEAR SIMPLES — PER CAPITA (versão corrigida)
# ============================================================
#
# EFG_por_mil_hab = β0 + β1 PIB_per_capita + ε
#
# ============================================================
 
X_simples = sm.add_constant(dados[["PIB_PC"]])
y_simples = dados["EFG_MIL_HAB"]
 
modelo_simples = sm.OLS(y_simples, X_simples).fit()
 
print("\n")
print("=" * 70)
print("2. REGRESSÃO LINEAR SIMPLES — PER CAPITA")
print("=" * 70)
print("\nModelo: EFG_por_mil_hab = β0 + β1(PIB_per_capita) + erro\n")
print(modelo_simples.summary())
 
coef_pib_pc = modelo_simples.params["PIB_PC"]
p_pib_pc = modelo_simples.pvalues["PIB_PC"]
 
print("\n--- Interpretação ---")
print(
    f"Para cada R$ 1 a mais de PIB per capita, o EFG por 1.000 "
    f"habitantes varia, em média, {coef_pib_pc:.6f} unidades."
)
print(
    f"R² (per capita) = {modelo_simples.rsquared:.6f}  "
    f"vs.  R² (bruto) = {modelo_bruto.rsquared:.4f}"
)
print(
    "A grande queda no R² mostra que boa parte da relação observada "
    "no nível bruto era efeito do TAMANHO das cidades (cidades maiores "
    "têm PIB e EFG maiores em valor absoluto), e não uma relação "
    "econômica real entre riqueza e geração de emprego por habitante."
)
if p_pib_pc < 0.05:
    print(f"Ainda assim, o efeito é estatisticamente significativo a 5% (p = {p_pib_pc:.6f}).")
else:
    print(f"Controlando o tamanho da cidade, o efeito deixa de ser significativo a 5% (p = {p_pib_pc:.6f}).")
 
 
# ============================================================
# ============================================================
# 3. MQO (REGRESSÃO MÚLTIPLA) — PER CAPITA
# ============================================================
#
# EFG_por_mil_hab = β0 + β1 PIB_per_capita + β2 DESASTRE + ε
#
# ============================================================
 
X = sm.add_constant(dados[["PIB_PC", "DESASTRE"]])
y = dados["EFG_MIL_HAB"]
 
modelo = sm.OLS(y, X).fit()
 
print("\n")
print("=" * 70)
print("3. MQO — REGRESSÃO MÚLTIPLA PER CAPITA (PIB_PC + DESASTRE)")
print("=" * 70)
print("\nModelo: EFG_por_mil_hab = β0 + β1(PIB_per_capita) + β2(Desastre) + erro\n")
print(modelo.summary())
 
intercepto = modelo.params["const"]
coef_pib = modelo.params["PIB_PC"]
coef_desastre = modelo.params["DESASTRE"]
p_pib = modelo.pvalues["PIB_PC"]
p_desastre = modelo.pvalues["DESASTRE"]
 
print("\n--- Coeficientes ---")
print(f"Intercepto (β0):      {intercepto:.6f}")
print(f"PIB per capita (β1):  {coef_pib:.6f}   (p-valor = {p_pib:.6f})")
print(f"Desastre (β2):        {coef_desastre:.6f}   (p-valor = {p_desastre:.6f})")
print(f"R²:                   {modelo.rsquared:.6f}")
 
print("\n--- Interpretação do coeficiente de Desastre (já controlando tamanho da cidade) ---")
if coef_desastre > 0:
    print(
        f"Controlando o PIB per capita, municípios/anos COM desastre geram, "
        f"em média, {coef_desastre:.2f} empregos formais A MAIS por 1.000 "
        f"habitantes do que os SEM desastre."
    )
else:
    print(
        f"Controlando o PIB per capita, municípios/anos COM desastre geram, "
        f"em média, {abs(coef_desastre):.2f} empregos formais A MENOS por "
        f"1.000 habitantes do que os SEM desastre."
    )
 
if p_desastre < 0.05:
    print(f"Efeito estatisticamente significativo a 5% (p = {p_desastre:.6f}).")
else:
    print(f"Efeito NÃO significativo a 5% (p = {p_desastre:.6f}).")
 
 
# ============================================================
# ============================================================
# 4. RAZÃO EFG / PIB (não muda com a população, mantida como está)
# ============================================================
# EFG/PIB já é uma razão entre dois totais do MESMO município,
# então o "tamanho" da cidade se cancela nessa conta. Por isso
# ela não precisa ser refeita per capita.
# ============================================================
 
dados["EFG_PIB"] = dados[COLUNA_EFG] / dados[COLUNA_PIB]
 
media_geral = dados["EFG_PIB"].mean()
efg_pib_com = dados.loc[dados["DESASTRE"] == 1, "EFG_PIB"]
efg_pib_sem = dados.loc[dados["DESASTRE"] == 0, "EFG_PIB"]
media_com = efg_pib_com.mean()
media_sem = efg_pib_sem.mean()
 
print("\n")
print("=" * 70)
print("4. RAZÃO EFG / PIB")
print("=" * 70)
print(f"\nMédia geral EFG/PIB:          {media_geral:.8f}")
print(f"Média EFG/PIB - Com desastre: {media_com:.8f}")
print(f"Média EFG/PIB - Sem desastre: {media_sem:.8f}")
 
variacao_emprego = ((media_com - media_sem) / media_sem) * 100
print(f"\nVariação percentual (Com vs. Sem desastre): {variacao_emprego:.2f}%")
 
 
# ============================================================
# 5. GERAÇÃO DE EMPREGO POR HABITANTE (versão corrigida por população)
# ============================================================
# Esta é a comparação equivalente ao item 4, mas usando o
# tamanho populacional como referência em vez do PIB — mostra
# quantos empregos formais foram gerados a cada 1.000 habitantes,
# COM e SEM desastre.
 
efg_mh_com = dados.loc[dados["DESASTRE"] == 1, "EFG_MIL_HAB"].mean()
efg_mh_sem = dados.loc[dados["DESASTRE"] == 0, "EFG_MIL_HAB"].mean()
variacao_efg_mh = ((efg_mh_com - efg_mh_sem) / efg_mh_sem) * 100
 
print("\n")
print("=" * 70)
print("5. EFG POR 1.000 HABITANTES — COM x SEM DESASTRE")
print("=" * 70)
print(f"\nEFG por mil hab. - Com desastre: {efg_mh_com:.2f}")
print(f"EFG por mil hab. - Sem desastre: {efg_mh_sem:.2f}")
print(f"Variação percentual: {variacao_efg_mh:.2f}%")
print(
    "\nCompare esse número com a variação do item 4 (EFG/PIB, "
    f"{variacao_emprego:.2f}%). Se os dois contarem histórias muito "
    "diferentes, é sinal de que o tamanho da cidade estava mesmo "
    "distorcendo a conclusão anterior."
)
 
 
# ============================================================
# 6. VARIAÇÃO DO PIB — BRUTO vs. PER CAPITA (COM x SEM DESASTRE)
# ============================================================
# Aqui está o ponto que você citou: a média do PIB BRUTO é
# facilmente puxada para cima por uma megacidade dentro do grupo.
# A média do PIB PER CAPITA não sofre desse problema, porque cada
# município já entra "do seu próprio tamanho".
 
pib_com_bruto = dados.loc[dados["DESASTRE"] == 1, COLUNA_PIB].mean()
pib_sem_bruto = dados.loc[dados["DESASTRE"] == 0, COLUNA_PIB].mean()
variacao_pib_bruto = ((pib_com_bruto - pib_sem_bruto) / pib_sem_bruto) * 100
 
pib_com_pc = dados.loc[dados["DESASTRE"] == 1, "PIB_PC"].mean()
pib_sem_pc = dados.loc[dados["DESASTRE"] == 0, "PIB_PC"].mean()
variacao_pib_pc = ((pib_com_pc - pib_sem_pc) / pib_sem_pc) * 100
 
print("\n")
print("=" * 70)
print("6. VARIAÇÃO DO PIB POR DESASTRE — BRUTO vs. PER CAPITA")
print("=" * 70)
print(f"\nPIB médio BRUTO       - Com desastre: R$ {pib_com_bruto:,.2f} mil  |  Sem: R$ {pib_sem_bruto:,.2f} mil")
print(f"Variação (bruto):      {variacao_pib_bruto:.2f}%")
print(f"\nPIB per capita médio  - Com desastre: R$ {pib_com_pc:,.2f}/hab  |  Sem: R$ {pib_sem_pc:,.2f}/hab")
print(f"Variação (per capita): {variacao_pib_pc:.2f}%")
print(
    "\nUse a variação PER CAPITA como referência principal no relatório — "
    "é a que não é distorcida por meia dúzia de cidades muito grandes "
    "concentradas em um dos grupos."
)
 
 
# ============================================================
# ============================================================
# 7. GRÁFICO PIB per capita x EFG por mil habitantes
# ============================================================
 
plt.figure(figsize=(9, 6))
plt.scatter(dados["PIB_PC"], dados["EFG_MIL_HAB"], alpha=0.4)
 
y_pred = modelo_simples.predict(X_simples)
ordem = dados["PIB_PC"].argsort()
plt.plot(dados["PIB_PC"].values[ordem], y_pred.values[ordem], color="red")
 
plt.xlabel("PIB per capita (R$/habitante)")
plt.ylabel("EFG por 1.000 habitantes")
plt.title("Relação entre PIB per capita e EFG por habitante")
plt.tight_layout()
plt.savefig("grafico_pib_efg_percapita.png", dpi=150)
plt.show()
 
# ============================================================
# 8. GRÁFICO — EFG por mil hab. por situação de desastre
# ============================================================
 
plt.figure(figsize=(7, 5))
plt.bar(["Sem desastre", "Com desastre"], [efg_mh_sem, efg_mh_com])
plt.ylabel("EFG por 1.000 habitantes")
plt.title("Geração de emprego por habitante x situação de desastre")
plt.tight_layout()
plt.savefig("grafico_efg_mil_hab_grupo.png", dpi=150)
plt.show()
 
# ============================================================
# 9. GRÁFICO — PIB per capita por situação de desastre
# ============================================================
 
plt.figure(figsize=(7, 5))
plt.bar(["Sem desastre", "Com desastre"], [pib_sem_pc, pib_com_pc])
plt.ylabel("PIB per capita (R$/habitante)")
plt.title("PIB per capita x situação de desastre")
plt.tight_layout()
plt.savefig("grafico_pib_percapita_grupo.png", dpi=150)
plt.show()