import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# ============================
# CONFIGURACIÓN
# ============================
# Rutas de los archivos Excel
cases_file = r"C:\Users\corted30\OneDrive - Medtronic PLC\Documents\Python-playwright\GenAI Reports\downloads\GenAI Processing.xlsx"
EHT_file = r"C:\Users\corted30\OneDrive - Medtronic PLC\Documents\Python-playwright\GenAI Reports\downloads\Submitted Details.xlsx"
EHT_file = r"C:\Users\corted30\OneDrive - Medtronic PLC\Documents\Python-playwright\GenAI Reports\downloads\Submitted Details.csv"
conversion_file = r"C:\Users\corted30\OneDrive - Medtronic PLC\Documents\Python-playwright\GenAI Reports\downloads\GenAI Initial Conversion Rate.xlsx"
volume_file = r"C:\Users\corted30\OneDrive - Medtronic PLC\Documents\Python-playwright\GenAI Reports\downloads\GenAI Volume Trend.xlsx"


# ============================
# LECTURA DE ARCHIVOS
# ============================
df1 = pd.read_excel(conversion_file)
df2 = pd.read_csv(EHT_file, encoding="utf-16", sep="\t")
df3 = pd.read_excel(cases_file)
df4 = pd.read_excel(volume_file)


# ============================
# TRANSFORMACIONES (ejemplos)
# ============================

# Ejemplo: eliminar filas con valores nulos
df1 = df1.dropna()



df2_modified = df2.drop(['Work Item Subject', 'HandleTime Category'], axis=1)
df2_modified["Handling Time"] = (
    df2_modified["Handling Time"]
    .astype(str)
    .str.replace(r"[^0-9]", "", regex=True)  # quita todo excepto dígitos
    .replace("", np.nan)                     # convierte cadenas vacías a NaN
)

df2_modified["Handling Time"] = (
    pd.to_numeric(df2_modified["Handling Time"], errors="coerce")
    .fillna(0)
    .astype(int)
)
df2_modified["Submitted Time (CST)"] = pd.to_datetime(df2_modified["Submitted Time (CST)"], errors="coerce")

df2_modified["Date"] = df2_modified["Submitted Time (CST)"].dt.date


ordenado = ['Employee Name', 'Handling Time', 'Queue Description', 'Submitted Time (CST)', 'Date', 'Reference']
df2_modified = df2_modified[ordenado]
conditions = [
    df2_modified["Queue Description"].str.contains("Review", case=False, na=False),
    df2_modified["Queue Description"].str.contains("No Response Required", case=False, na=False),
    df2_modified["Queue Description"].str.contains("New Intent", case=False, na=False)
]

values = ["Review", "NRR", "New Intent"]

df2_modified["queue"] = np.select(conditions, values, default="Other")
queue_col = df2_modified.pop("queue")

pos = df2_modified.columns.get_loc("Queue Description")

df2_modified.insert(pos, "queue", queue_col)



# CREAR COLUMNA "Cluster"
cluster_conditions = [
    df2_modified["Queue Description"].str.contains(r"\b(ARG|CHL|URY|PER)\b", case=False, na=False, regex=True),
    df2_modified["Queue Description"].str.contains(r"\b(MEX|PAN|CRI)\b", case=False, na=False, regex=True),
    df2_modified["Queue Description"].str.contains(r"\b(COL|PRI|DOM)\b", case=False, na=False, regex=True),
    df2_modified["Queue Description"].str.contains(r"\b(BRA)\b", case=False, na=False, regex=True)
]

cluster_values = ["SOLA", "NOLA", "CELA", "BRAZIL"]

df2_modified["Cluster"] = np.select(cluster_conditions, cluster_values, default="Other")


cluster_col = df2_modified.pop("Cluster")
pos_cluster = df2_modified.columns.get_loc("Handling Time") + 1
df2_modified.insert(pos_cluster, "Cluster", cluster_col)

df1 = df1.T
# Convert column names to strings first
df1.columns = df1.columns.astype(str)
df1_clean = df1.rename(columns={'1':'GenAI: Inbound Queue Received Volume',
                                '2':'GenAI: Misdirected Order Queue Transfer in Volume',
                                '3':'GenAI: New Intent Queue Transfer in Volume',
                                '4':'GenAI: No Response Required Queue Transfer in Volume',
                                '5':'GenAI: Review Queue Received Volume'})
# Drop the 'deleteable' column
df1_clean = df1_clean.drop('6', axis=1)
# Drop the first row (index 0)
df1_clean = df1_clean.iloc[1:]
# Calculate Automatic Transfer using df1_clean instead of df1
df1_clean["Automatic Transfer"] = df1_clean['GenAI: Inbound Queue Received Volume'] - df1_clean[['GenAI: Misdirected Order Queue Transfer in Volume', 
                                                                                                'GenAI: New Intent Queue Transfer in Volume', 
                                                                                                'GenAI: No Response Required Queue Transfer in Volume', 
                                                                                                'GenAI: Review Queue Received Volume']].sum(axis=1)

# ============================
# PARSE Y FILTRO DE df3
# ============================

if 'Inbound Email Created' not in df3.columns:
    raise KeyError("'Inbound Email Created' column not found in df3")

# Limpiar espacios y parsear fechas
df3['Inbound Email Created'] = df3['Inbound Email Created'].astype(str).str.strip()

df3['Inbound Email Created Parsed'] = pd.to_datetime(
    df3['Inbound Email Created'],
    errors='coerce',
    infer_datetime_format=True
)
df3["Inbound Email Created Parsed"] = df3["Inbound Email Created Parsed"].dt.date
today = datetime.now().date()
weekday = today.weekday()  # 0 = lunes, 6 = domingo

if weekday == 0:  # Si hoy es lunes
    days_to_subtract = 3  # retrocede al viernes
else:
    days_to_subtract = 1  # en cualquier otro día, retrocede solo un día

yesterday = today - timedelta(days=days_to_subtract)
df3_yesterday = df3[df3["Inbound Email Created Parsed"] == yesterday].copy()


df4 = df4.T
# Eliminar las dos primeras filas
df4 = df4.iloc[2:].copy()

# Seleccionar solo las primeras dos columnas
df4 = df4.iloc[:, :2]

# Renombrar columnas
df4.columns = ["GenAI: Inquiry Volume", "GenAI: Inbound Queue Received Volume"]

# (opcional) Convertir el índice a fecha
df4.index = pd.to_datetime(df4.index, format="%Y%m%d").date
df4.drop('GenAI: Inbound Queue Received Volume', axis=1, inplace=True)

print(df4)


# Export refurbished dataframes to an Excel file (one sheet each)

try:
   timestamp = datetime.now().strftime('%Y%m%d')
   out_path = r"C:\Users\corted30\OneDrive - Medtronic PLC\Documents\GenAI Daily Report\GenAI Daily Report.xlsx"
   with pd.ExcelWriter(out_path, engine='openpyxl') as writer:
        df1_clean.to_excel(writer, sheet_name='Conversion rate', index=True)
        df2_modified.to_excel(writer, sheet_name='AHT', index=False)
        df3_yesterday.to_excel(writer, sheet_name='Triage', index=False)
        df4.to_excel(writer, sheet_name='Total Volume', index=True)
   print(f"Refurbished Excel file written to: {out_path}")
except Exception as e:
    print("Failed to write Excel file:", e)

# -------------------------
# RESULTADOS
# ============================
#print("\nTransformaciones completadas.")
#print("Primeras filas de cada DataFrame:")
#print(df1_clean.columns.tolist())


#print("DF2:\n", df2_modified.head())
#print("DF3:\n", df3)
