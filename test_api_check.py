import sys
sys.path.insert(0, r'C:\Users\ekrde\OneDrive\ML2025\match-score-soccer')

from api.client import FootballAPIClient
import logging

logging.basicConfig(level=logging.INFO)

try:
    client = FootballAPIClient()
    print("[OK] Cliente creado exitosamente")
    
    # Prueba 1: Listar competiciones
    print("\n[TEST 1] Obtener competiciones disponibles...")
    competitions = client.get_competitions()
    print(f"[OK] Competiciones obtenidas: {len(competitions)} disponibles")
    for comp in competitions[:3]:
        print(f"  - {comp.get('code')}: {comp.get('name')}")
    
    # Prueba 2: Obtener partidos de Premier League
    print("\n[TEST 2] Obtener partidos de Premier League (FINISHED)...")
    pl_matches = client.get_matches("PL", status="FINISHED")
    print(f"[OK] Partidos PL: {pl_matches['count']} (FINISHED)")
    if pl_matches['matches']:
        m = pl_matches['matches'][0]
        print(f"  Ejemplo: {m.get('home_team')} {m.get('home_score')} - {m.get('away_score')} {m.get('away_team')}")
    
    # Prueba 3: Obtener partidos programados
    print("\n[TEST 3] Obtener partidos PROGRAMADOS en Premier League...")
    scheduled = client.get_scheduled_matches("PL")
    print(f"[OK] Partidos PROGRAMADOS en PL: {scheduled['count']}")
    if scheduled['matches']:
        m = scheduled['matches'][0]
        print(f"  Ejemplo: {m.get('home_team')} vs {m.get('away_team')} ({m.get('utc_date')})")
    
    # Prueba 4: Obtener todas las competiciones
    print("\n[TEST 4] Obtener partidos PROGRAMADOS de TODAS las competiciones...")
    all_scheduled = client.get_all_scheduled()
    total = sum(len(matches) for matches in all_scheduled.values())
    print(f"[OK] Total partidos programados: {total}")
    for comp_code, matches in list(all_scheduled.items())[:5]:
        print(f"  - {comp_code}: {len(matches)} partidos")
    
    print("\n[SUCCESS] Todas las pruebas completadas!")
    
except Exception as e:
    print(f"[ERROR] {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
