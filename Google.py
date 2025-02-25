from google.oauth2.service_account import Credentials
from oauth2client.service_account import ServiceAccountCredentials
import gspread



# Функция для авторизации в Google API
def authorize_google_api(credentials_file):
    scope = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name(credentials_file, scope)
    client = gspread.authorize(creds)
    return client


# Функция для добавления данных в Google Sheets
def append_to_google_sheets(credentials_file, spreadsheet_url, excel_file, sheet_name="From JSON"):
   ''' try:
        # Авторизация
        client = authorize_google_api(credentials_file)

        # Открываем таблицу и лист
        spreadsheet = client.open_by_url(spreadsheet_url)
        worksheet = spreadsheet.worksheet(sheet_name)

        # Добавляем данные в новую строку
        worksheet.append_row(excel_file)
        #print("Данные успешно добавлены в таблицу Google Sheets.")
    except Exception as e:
        #print(f"Ошибка при записи данных: {e}")
'''

