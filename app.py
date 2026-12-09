"""简单的待办事项 API，用来给 CI/CD 流水线当被测对象。"""
import os
from flask import Flask, jsonify, request

app = Flask(__name__)

# 内存存储，演示用；重启就清空，无所谓
_TODOS = {}
_NEXT_ID = 1


@app.route("/")
def index():
    return jsonify({"app": "flask-cicd-demo", "status": "ok"})


@app.route("/health")
def health():
    return jsonify({"healthy": True})


@app.route("/api/todos", methods=["GET"])
def list_todos():
    return jsonify(list(_TODOS.values()))


@app.route("/api/todos", methods=["POST"])
def create_todo():
    global _NEXT_ID
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title 不能为空"}), 400
    todo = {"id": _NEXT_ID, "title": title, "done": False}
    _TODOS[_NEXT_ID] = todo
    _NEXT_ID += 1
    return jsonify(todo), 201


@app.route("/api/todos/<int:todo_id>", methods=["PUT"])
def update_todo(todo_id):
    todo = _TODOS.get(todo_id)
    if todo is None:
        return jsonify({"error": "不存在"}), 404
    data = request.get_json(silent=True) or {}
    if "done" in data:
        todo["done"] = bool(data["done"])
    if "title" in data and data["title"].strip():
        todo["title"] = data["title"].strip()
    return jsonify(todo)


if __name__ == "__main__":
    # 容器里监听所有网卡，端口走环境变量，默认 5000
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
