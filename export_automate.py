import os, pathlib
from datetime import datetime
from playwright.sync_api import sync_playwright
from dotenv import load_dotenv

load_dotenv()

REPORT_URL = os.getenv("PBI_REPORT_URL", "").strip()
BASE_DIR = pathlib.Path(__file__).parent.resolve()
DOWNLOAD_DIR = (BASE_DIR / "downloads").resolve()
PERSISTENT_DIR = (BASE_DIR / ".pw-user").resolve()
HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"

DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
PERSISTENT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(PERSISTENT_DIR),
            accept_downloads=True,
            headless=HEADLESS,
        )
        page = ctx.new_page()
        page.set_default_timeout(45000)

        print("[INFO] Abriendo reporte...")
        page.goto(REPORT_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(8000)

        # Abrir panel de bookmarks
        print("[INFO] Abriendo bookmarks...")
        page.locator("button.pendo-viz-bookmark").click()

        # Seleccionar bookmark "Automatizacion"
        print("[INFO] Seleccionando bookmark 'bo region'...")
        bookmark = page.locator("div[role='menu'] >> text=BO region")
        bookmark.click()

        # Esperar a que cambie el contenido después de aplicar el bookmark
        page.wait_for_timeout(6000)

        # Buscar la tabla dentro del iframe del reporte
        print("[INFO] Buscando tabla con columna 'Total'...")
        frame = page.frame_locator("iframe").first

        # Encuentra la celda "Total"
        table_cell = frame.get_by_text("Total", exact=False)
        table_cell.scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        try:
            table_cell.click(timeout=5000)
        except Exception:
            table_cell.evaluate("el => el.click()")
        page.wait_for_timeout(1500)  # Espera extra para que aparezca el botón

        # Busca el botón directamente en el frame
        more_options = frame.locator('button[data-testid="visual-more-options-btn"]')
        more_options.wait_for(state="visible", timeout=20000)
        print(f"[DEBUG] Botones encontrados: {more_options.count()}")
        try:
            more_options.first.click(timeout=5000)
        except Exception:
            more_options.first.evaluate("el => el.click()")
        page.wait_for_timeout(2000)

        export_btn = frame.get_by_role("menuitem", name="Export data")
        export_btn.scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        try:
            export_btn.click(timeout=5000)
        except Exception:
            export_btn.evaluate("el => el.click()")
        page.wait_for_timeout(1500)


        # Clic final en Export (forzado usando data-testid, dentro del frame)
        export_final_btn = frame.locator('button[data-testid="export-btn"]')
        export_final_btn.scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        try:
            export_final_btn.click(timeout=5000)
        except Exception:
            export_final_btn.evaluate("el => el.click()")
        page.wait_for_timeout(1500)

        with page.expect_download() as dl_info:
            pass  # La descarga ya se dispara con el click anterior

        download = dl_info.value
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"export powerbi.xlsx"
        file_path = DOWNLOAD_DIR / filename
        download.save_as(file_path)

        print(f"[OK] Exportación completada: {file_path}")
        ctx.close()


if __name__ == "__main__":
    main()
