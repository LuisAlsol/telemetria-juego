from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
import os
from datetime import datetime
import json
from fastapi.responses import JSONResponse

app = FastAPI(title="API Telemetría - Servidor de Juego")

CARPETA_GUARDADO = "saves_telemetria"
if not os.path.exists(CARPETA_GUARDADO):
    os.makedirs(CARPETA_GUARDADO)

# --- 1. ESQUEMAS DE DATOS ---
class LevelData(BaseModel):
    levelName: str
    timeSpent: float
    attempts: int
    deaths: int
    completedLevel: bool

class RunData(BaseModel):
    totalRunTime: float
    totalAttempts: int
    totalDeaths: int
    completedRun: bool
    levelsHistory: List[LevelData]

class TelemetryPayload(BaseModel):
    playerName: str
    runData: RunData

@app.get("/descargar-runs")
async def descargar_runs():
    lista_global_runs = []

    # Verificamos si la carpeta existe y tiene archivos
    if os.path.exists(CARPETA_GUARDADO):
        # Listamos todos los archivos que terminen en .json
        archivos = [f for f in os.listdir(CARPETA_GUARDADO) if f.endswith('.json')]
        
        for archivo in archivos:
            ruta_archivo = os.path.join(CARPETA_GUARDADO, archivo)
            try:
                with open(ruta_archivo, "r", encoding="utf-8") as f:
                    datos_partida = json.load(f)
                    # Añadimos un campo extra con el nombre del archivo origen por si necesitas rastrearlo
                    datos_partida["archivo_origen"] = archivo
                    lista_global_runs.append(datos_partida)
            except Exception as e:
                # Si un archivo está corrupto, lo saltamos para no romper la descarga total
                print(f"Error al leer el archivo {archivo}: {str(e)}")

    # Empaquetamos todo dentro de un objeto maestro estructurado
    base_datos_unificada = {
        "total_runs_registradas": len(lista_global_runs),
        "fecha_extraccion": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "runs": lista_global_runs
    }

    return JSONResponse(
        content=base_datos_unificada,
        headers={"Content-Disposition": "attachment; filename=telemetria_global_unificada.json"}
    )

@app.post("/upload-run")
async def upload_run(payload: TelemetryPayload):
    # Formato de fecha corregido para evitar colisiones en nombres
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    nombre_limpio = "".join(c for c in payload.playerName if c.isalnum() or c in ("-", "_")).strip()
    if not nombre_limpio:
        nombre_limpio = "anonimo"

    nombre_archivo = f"run_{nombre_limpio}_{timestamp}.json"
    ruta_completa = os.path.join(CARPETA_GUARDADO, nombre_archivo)

    # Escritura del JSON en el disco
    with open(ruta_completa, "w", encoding="utf-8") as f:
        json.dump(payload.model_dump(), f, indent=2, ensure_ascii=False)

    # Impresión estructurada en consola
    print("\n" + "="*50)
    print(f"RUN GUARDADA EN DISCO: {nombre_archivo}")
    print("="*50)
    print(f"Jugador: {payload.playerName}")
    print(f"Tiempo Total de la Run: {payload.runData.totalRunTime:.2f}s")
    print(f"Muertes Totales: {payload.runData.totalDeaths}")
    print(f"Completo la Run: {payload.runData.completedRun}")
    print("-"*50)
    print("DETALLE DE LOS NIVELES JUGADOS:")
    
    # Ciclo para desglosar la información única de cada nivel
    for i, nivel in enumerate(payload.runData.levelsHistory, 1):
        status = "PASO" if nivel.completedLevel else "ABANDONO"
        print(f"  {i}. Escena: {nivel.levelName}")
        print(f"     Tiempo: {nivel.timeSpent:.2f}s | Muertes: {nivel.deaths} | Intentos: {nivel.attempts} | [{status}]")
    
    print("="*50 + "\n")
    
    return {"status": "success", "message": f"Partida guardada exitosamente como {nombre_archivo}"}
