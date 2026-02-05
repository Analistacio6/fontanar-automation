@echo off
echo ========================================
echo  DESPLIEGUE AUTOMATICO FONTANAR
echo ========================================

REM Configurar proyecto
echo 1. Configurando proyecto altum-forms-dashboard...
gcloud config set project altum-forms-dashboard

REM Habilitar APIs
echo 2. Habilitando APIs necesarias...
gcloud services enable cloudfunctions.googleapis.com
gcloud services enable firestore.googleapis.com

REM Configurar Firestore
echo 3. Configurando Firestore...
gcloud firestore databases create --region=us-central1 --type=firestore-native 2>nul || echo Firestore ya existe o error ignorado

REM Verificar archivo credentials.json
echo 4. Verificando credenciales...
if not exist "credentials.json" (
    echo ERROR: No se encontro credentials.json
    echo Descarga el JSON de Service Account y guardalo como credentials.json
    pause
    exit /b 1
)

REM Crear archivo de variables de entorno
echo 5. Creando variables de entorno...
python -c "import json; data=json.load(open('credentials.json')); print('GOOGLE_CREDS: \"' + json.dumps(data).replace('\"', '\\\"') + '\"')" > env_vars_temp.txt

echo DB_HOST: "34.148.152.58" > .env.yaml
echo DB_USER: "Bavaria" >> .env.yaml
echo DB_PASSWORD: "Wy3fCdvjnmeX6AH0YbmF" >> .env.yaml
echo GOOGLE_SHEET_ID: "1_oJo9G0C-s78soF7aXhM7ETnrMxeJPzdcpnEfPf7_BU" >> .env.yaml
type env_vars_temp.txt >> .env.yaml
del env_vars_temp.txt

REM Desplegar Cloud Function
echo 6. Desplegando Cloud Function...
gcloud functions deploy fontanar-downloader ^
    --runtime=python39 ^
    --region=us-central1 ^
    --source=. ^
    --entry-point=descargar_fontanar ^
    --trigger-http ^
    --allow-unauthenticated ^
    --memory=512MB ^
    --timeout=540s ^
    --max-instances=1 ^
    --env-vars-file=.env.yaml

REM Obtener URL
echo 7. Obteniendo URL de la funcion...
for /f "tokens=*" %%a in ('gcloud functions describe fontanar-downloader --region=us-central1 --format^="value(httpsTrigger.url)"') do set FUNCTION_URL=%%a

echo ========================================
echo ¡DESPLIEGUE COMPLETADO!
echo ========================================
echo.
echo URL de la funcion: %FUNCTION_URL%
echo.
echo Para probar:
echo 1. Descarga completa: curl "%FUNCTION_URL%?full=true"
echo 2. Descarga incremental: curl "%FUNCTION_URL%"
echo.
echo Para ver logs: gcloud functions logs read fontanar-downloader --limit=20
echo.
pause