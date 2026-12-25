# Мини-IPFS

Реализовал загрузку и скачивание файлов по CID. Файлы делятся на чанки и копируются между нодами по HTTP. Сервис uploader создаёт SVG-картинку и загружает её на первую ноду.

Выполнил оба дополнительных задания. Чанки и манифесты хранятся в PostgreSQL, а ноды автоматически обнаруживают новые реплики через таблицу адресов.

### Запуск проекта и подключение третьей ноды: 

```bash
docker compose up -d --build
docker compose up -d --build node3
```

### Тесты

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python check_replication.py --extra
```
