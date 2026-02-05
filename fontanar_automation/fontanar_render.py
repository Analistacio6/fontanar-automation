import os
import mysql.connector
import pandas as pd
import gspread
import json
import time
from google.oauth2.service_account import Credentials
from datetime import datetime

# Cargar credenciales Google desde variable de entorno
GOOGLE_CREDS_JSON = os.environ.get('GOOGLE_CREDS_JSON')
if not GOOGLE_CREDS_JSON:
    # Intentar desde archivo si está en desarrollo
    try:
        with open('credentials.json', 'r') as f:
            GOOGLE_CREDS_JSON = f.read()
    except:
        pass

def descargar_fontanar():
    print(f"🔄 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Iniciando descarga...")
    
    try:
        # 1. Conectar a Google Sheets
        creds_dict = json.loads(GOOGLE_CREDS_JSON)
        creds = Credentials.from_service_account_info(
            creds_dict,
            scopes=['https://www.googleapis.com/auth/spreadsheets']
        )
        gc = gspread.authorize(creds)
        
        spreadsheet = gc.open_by_key(os.environ.get('GOOGLE_SHEET_ID'))
        
        try:
            worksheet = spreadsheet.worksheet('RESUMEN TURNOS')
        except:
            worksheet = spreadsheet.add_worksheet('RESUMEN TURNOS', 1000, 20)
            headers = ['FECHA_DIA','USUARIO','CLIENTE','PUESTO','REGIONAL',
                      'CEDULA_INICIO','CEDULA_FIN','NOMBRES_INICIO','NOMBRES_FIN',
                      'FECHA_INICIO','FECHA_FIN','MARCA_INI','MARCA_FIN',
                      'OBS_INI','OBS_FIN','DURACION_TURNO','ID_REFERENCIA']
            worksheet.append_row(headers)
        
        # 2. Obtener último ID
        columna_ids = worksheet.col_values(17)
        ultimo_id = 197121759
        if len(columna_ids) > 1:
            for id_str in reversed(columna_ids[1:]):
                if id_str and id_str.strip().isdigit():
                    ultimo_id = int(id_str.strip())
                    break
        
        print(f"📊 Último ID: {ultimo_id}")
        
        # 3. Conectar a MySQL y descargar
        conn = mysql.connector.connect(
            host=os.environ.get('DB_HOST'),
            user=os.environ.get('DB_USER'),
            password=os.environ.get('DB_PASSWORD'),
            database='forms_altum_hist',
            connection_timeout=30
        )
        
        query = """
        SELECT 
            DATE(qag.device_date) as FECHA_DIA,
            COALESCE(u.name, '') as USUARIO,
            COALESCE(c.name, '') as CLIENTE,
            MAX(IF(qa.question_id = 87144, IFNULL(qo.value, qa.value), NULL)) as PUESTO,
            MAX(IF(qa.question_id = 87146, IFNULL(qo.value, qa.value), NULL)) as REGIONAL,
            MAX(IF(qa.question_id = 87141, IFNULL(qo.value, qa.value), NULL)) as CEDULA_INICIO,
            MAX(IF(qa.question_id = 87141, IFNULL(qo.value, qa.value), NULL)) as CEDULA_FIN,
            MAX(IF(qa.question_id = 87140, IFNULL(qo.value, qa.value), NULL)) as NOMBRES_INICIO,
            MAX(IF(qa.question_id = 87140, IFNULL(qo.value, qa.value), NULL)) as NOMBRES_FIN,
            MIN(qag.device_date) as FECHA_INICIO,
            MAX(qag.device_date) as FECHA_FIN,
            MAX(IF(qa.question_id = 87145, qa.value, NULL)) as MARCA_INI,
            MAX(IF(qa.question_id = 87145, qa.value, NULL)) as MARCA_FIN,
            MAX(IF(qa.question_id = 87148, qa.value, NULL)) as OBS_INI,
            MAX(IF(qa.question_id = 87148, qa.value, NULL)) as OBS_FIN,
            TIMESTAMPDIFF(MINUTE, MIN(qag.device_date), MAX(qag.device_date)) as DURACION_TURNO,
            qag.question_answer_group_id as ID_REFERENCIA
        FROM question_answer_group qag
        INNER JOIN question_answer qa ON qag.question_answer_group_id = qa.question_answer_group_id
        LEFT JOIN question_option qo ON qa.question_option_id = qo.question_option_id
        LEFT JOIN client c ON qag.client_id = c.client_id
        LEFT JOIN user u ON qag.user_id = u.user_id
        WHERE qag.form_id = 2929
            AND c.name LIKE %s
            AND qag.question_answer_group_id > %s
        GROUP BY qag.question_answer_group_id
        ORDER BY qag.question_answer_group_id ASC
        LIMIT 300
        """
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, ('%FONTANAR%', ultimo_id))
        resultados = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        if resultados:
            print(f"✅ {len(resultados)} nuevos registros encontrados")
            
            # 4. Subir a Google Sheets
            datos_lista = [list(fila.values()) for fila in resultados]
            
            for i in range(0, len(datos_lista), 50):
                batch = datos_lista[i:i+50]
                worksheet.append_rows(batch)
                time.sleep(1)
            
            print(f"📤 {len(resultados)} registros subidos")
        else:
            print("📭 No hay datos nuevos")
            
        print("✅ Descarga completada")
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    descargar_fontanar()