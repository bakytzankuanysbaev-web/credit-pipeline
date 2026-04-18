import uvicorn
from api.routes import app

if __name__ == "__main__":
    print("🚀 Запускаем Credit Pipeline API...")
    print("📖 Документация: http://localhost:8000/docs")
    print("🔍 Kibana:       http://localhost:5601")
    print("📨 Kafka UI:     http://localhost:8080")
    uvicorn.run(app, host="0.0.0.0", port=8000)