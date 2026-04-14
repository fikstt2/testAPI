import requests
import hashlib
import time

# Конфигурация
BASE_URL = "http://localhost:8000"
USER_EMAIL = "user@example.com"
USER_PASS = "user123"
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASS = "admin123"
WEBHOOK_SECRET = "webhook-secret-key" # Должен совпадать с ENV в docker-compose

def get_token(email, password, role="user"):
    url = f"{BASE_URL}/auth/login/{role}"
    resp = requests.post(url, json={"email": email, "password": password})
    if resp.status_code == 200:
        return resp.json()["access_token"]
    else:
        print(f"Ошибка входа: {resp.text}")
        return None

def test_user_flow(token):
    headers = {"Authorization": f"Bearer {token}"}
    
    # Профиль
    print("Проверка профиля пользователя...")
    me = requests.get(f"{BASE_URL}/user/me", headers=headers).json()
    print(f"ID: {me['id']}, Имя: {me['full_name']}")
    
    # Счета
    print("Проверка счетов...")
    accounts = requests.get(f"{BASE_URL}/user/accounts", headers=headers).json()
    for acc in accounts:
        print(f"Счет {acc['id']}, Баланс: {acc['balance']}")
    
    return me['id'], accounts[0]['id'] if accounts else None

def test_admin_flow(token):
    headers = {"Authorization": f"Bearer {token}"}
    
    # Список пользователей
    print("Админ: Проверка мониторинга...")
    users = requests.get(f"{BASE_URL}/admin/users", headers=headers).json()
    print(f"Всего пользователей: {len(users)}")
    
    # Создание нового пользователя
    print("Админ: Создание нового пользователя...")
    new_user_data = {
        "email": f"test_{int(time.time())}@example.com",
        "full_name": "Autotest User",
        "password": "testpassword"
    }
    resp = requests.post(f"{BASE_URL}/admin/users", json=new_user_data, headers=headers)
    if resp.status_code == 201:
        new_user = resp.json()
        print(f"Пользователь создан: {new_user['id']}")
        
        # Удаление
        print("Админ: Удаление созданного пользователя...")
        requests.delete(f"{BASE_URL}/admin/users/{new_user['id']}", headers=headers)
        print("Пользователь удален.")

def test_webhook(user_id, account_id):
    print("Webhook: Отправка тестового платежа...")
    tx_id = f"tx_{int(time.time())}"
    amount = 50.0
    
    # Расчет подписи
    amount_str = "{:.2f}".format(amount)
    hash_str = f"{account_id}{amount_str}{tx_id}{user_id}{WEBHOOK_SECRET}"
    signature = hashlib.sha256(hash_str.encode()).hexdigest()
    
    payload = {
        "transaction_id": tx_id,
        "account_id": account_id,
        "user_id": user_id,
        "amount": amount,
        "signature": signature
    }
    
    resp = requests.post(f"{BASE_URL}/webhook/payment", json=payload)
    print(f"Результат вебхука: {resp.status_code}, {resp.json()}")
    
    # Проверка идемпотентности
    print("Webhook: Проверка идемпотентности (повторный запрос)...")
    resp2 = requests.post(f"{BASE_URL}/webhook/payment", json=payload)
    print(f"Результат (должно быть 200 и сообщение об обработке): {resp2.status_code}, {resp2.json()}")

if __name__ == "__main__":
    print("--- ЗАПУСК ИНТЕГРАЦИОННОГО ТЕСТА ---")
    
    user_token = get_token(USER_EMAIL, USER_PASS, "user")
    if user_token:
        uid, aid = test_user_flow(user_token)
        if uid and aid:
            test_webhook(uid, aid)
    
    admin_token = get_token(ADMIN_EMAIL, ADMIN_PASS, "admin")
    if admin_token:
        test_admin_flow(admin_token)
    
    print("--- ТЕСТ ЗАВЕРШЕН ---")
