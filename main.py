"""Ejecuta el pipeline completo: bronze -> silver -> gold -> reportes."""

import logging
import time

from src import bronze, gold, reportes, silver


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    log = logging.getLogger("pipeline")

    inicio = time.perf_counter()
    for nombre, paso in [("bronze", bronze.ejecutar), ("silver", silver.ejecutar), ("gold", gold.ejecutar), ("reportes", reportes.ejecutar)]:
        t = time.perf_counter()
        log.info("=== %s ===", nombre.upper())
        paso()
        log.info("=== %s terminado en %.1f s ===", nombre, time.perf_counter() - t)
    log.info("Pipeline completo en %.1f s", time.perf_counter() - inicio)


if __name__ == "__main__":
    main()
