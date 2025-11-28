import pandas as pd
import pathlib
from datetime import datetime

# ================================
# CONFIGURACIÓN
# ================================
DOWNLOAD_DIR = pathlib.Path(__file__).parent.resolve() / "downloads"
INSIGHTS_FILE_PATTERN = DOWNLOAD_DIR / "export powerbi.xlsx"
MASTER_FILE = DOWNLOAD_DIR / "STRATEGIC ROSTER FY26.xlsm"
OUTPUT_FILE = r"C:\Users\corted30\OneDrive - Medtronic PLC\Documents\Python-playwright\Backorder Region\Reportes\Reporte Backorder.xlsx"

# ================================
# LECTURA DE ARCHIVOS
# ================================
df1 = pd.read_excel(INSIGHTS_FILE_PATTERN)
df2 = pd.read_excel(MASTER_FILE)

# ================================
# MODIFICACIÓN DE SALES ORG
# ================================


# ================================
# MERGE (XLOOKUP)
# ================================
df1 = df1.merge(
    df2[['SAP CODE', 'Status']],          
    left_on='SOLD_TO_CUST_ID',            
    right_on='SAP CODE',                  
    how='left',                           
    suffixes=("", "_df2")
)

# Renombrar y limpiar
df1.rename(columns={'Status': 'DIST_CHAN_DESC_Custom'}, inplace=True)
df1.drop(columns=['SAP CODE'], inplace=True)


if "Sales Org" in df1.columns and "Consensus Country Group" in df1.columns:
    df1.loc[df1['Sales Org'] == 'S003 - Latin America - USA', 'Consensus Country Group'] = 'LATAM DISTRIBUTOR'
# ================================
# RELLENAR DIST_CHAN_DESC_Custom
# ================================
mapping = {
    10: "Direct Distribution",
    20: "Distributor",
    25: "Strategic",
    30: "Patient"
}

df1['DIST_CHAN_DESC_Custom'] = df1['DIST_CHAN_DESC_Custom'].fillna(
    df1['DIST_CHAN_ID'].map(mapping)
)

if "Sales Org" in df1.columns:
    df1 = df1[df1["Sales Org"].notna() & (df1["Sales Org"].astype(str).str.strip() != "")]
    
else:
    print("⚠️ La columna 'Sales Org' no se encontró en df1")

# ================================
# GUARDAR RESULTADO
# ================================
df1.to_excel(OUTPUT_FILE, index=False)
print(f"Archivo generado exitosamente: {OUTPUT_FILE}")
