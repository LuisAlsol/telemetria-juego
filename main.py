from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
import os
from datetime import datetime
import json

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

# --- 2. ENDPOINT RECEPTOR ---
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