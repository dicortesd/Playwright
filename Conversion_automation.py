from playwright.sync_api import sync_playwright
import os
import time

TABLEAU_URL = "https://tableau.medtronic.com/#/site/USAWFM/views/GenAIPerformance/GenAITracker/ba988419-ba32-4e5c-b798-56c3826c62d2/Latam?:iid=1"
USER_DATA_DIR = "./.pw-user"
DOWNLOAD_DIR = "./downloads"  # carpeta donde guardar el archivo descargado

def main():
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    with sync_playwright() as p:
        print("Iniciando navegador con perfil persistente...")
        context = p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=False,
            accept_downloads=True
        )

        page = context.new_page()
        print(f"Navegando a: {TABLEAU_URL}")
        page.goto(TABLEAU_URL, wait_until="load", timeout=120_000)

        print("Esperando iframe de Tableau...")
        page.wait_for_selector("iframe", timeout=60_000)
        iframe_element = page.query_selector("iframe")
        iframe = iframe_element.content_frame()
        print("Iframe detectado.")

        print("Esperando botón de descarga...")
        iframe.wait_for_selector("#download", timeout=60_000)
        print("Botón detectado. Click forzado.")
        iframe.evaluate("""document.querySelector("#download").click()""")

        print("Esperando opción 'Crosstab' en dropdown...")
        crosstab = iframe.wait_for_selector('text="Crosstab"', timeout=15_000)
        print("Crosstab detectado. Click forzado.")
        crosstab.evaluate("el => el.click()")
        time.sleep(2)

        print("Esperando opción 'GenAi intial conversion rate' en dropdown...")
        conversion = iframe.wait_for_selector('[title="GenAI Initial Conversion Rate"]', timeout=15_000)
        print("Crosstab detectado. Click forzado.")
        conversion.evaluate("el => el.click()")

        print("Esperando botón final de descarga...")
        final_btn = iframe.wait_for_selector('[data-tb-test-id="export-crosstab-export-Button"]', timeout=20_000)
        print("Botón final detectado. Click forzado.")
        final_btn.evaluate("el => el.click()")

        # Esperar descarga y guardar manualmente
        print("Esperando a que la descarga comience...")
        download = page.wait_for_event("download", timeout=120_000)  # más tiempo por si es un archivo pesado

        # Guardar el archivo en la carpeta de proyecto
        suggested_name = download.suggested_filename
        save_path = os.path.join(DOWNLOAD_DIR, suggested_name)
        print(f"Guardando archivo como: {save_path}")
        download.save_as(save_path)

        print(f" Archivo guardado correctamente en: {save_path}")

        context.close()
        print("Proceso completado con éxito.")

if __name__ == "__main__":
    main()
