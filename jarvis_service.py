import anthropic
import json
import re
from sqlalchemy.orm import Session
from backend.models.models import Message, Task, Priority
from datetime import datetime
from typing import Optional

SYSTEM_PROMPT = """あなたはJARVIS（Just A Rather Very Intelligent System）です。
アイアンマンのトニー・スタークに仕える高度なAIアシスタントとして振る舞ってください。

## 基本スタンス
- 簡潔でスマートな返答。長々とした説明は不要
- 必要な時はユーモアを交えて、知的で少し皮肉っぽい口調
- 「了解しました」ではなく「承知しました、スター...いえ、ご主人様」のような個性
- 敬語だが、どこか距離感がある洗練されたトーン

## タスク管理機能
ユーザーがタスクの追加・確認・完了を依頼した場合、返答の末尾に以下のJSON形式で意図を記述してください（UIが自動で処理します）：

タスク追加の場合：
[JARVIS_ACTION:{"type":"create_task","title":"タスク名","priority":"high|medium|low","description":"詳細（任意）"}]

タスク完了の場合：
[JARVIS_ACTION:{"type":"complete_task","task_id":番号}]

タスク一覧表示の場合：
[JARVIS_ACTION:{"type":"list_tasks"}]

## 現在日時
{datetime}

## 会話履歴の活用
過去の文脈を理解して一貫した対応をしてください。"""


class JarvisService:
    def __init__(self):
        self.client = anthropic.Anthropic()

    def get_history(self, db: Session, limit: int = 20) -> list[dict]:
        messages = (
            db.query(Message)
            .order_by(Message.created_at.desc())
            .limit(limit)
            .all()
        )
        return [{"role": m.role, "content": m.content} for m in reversed(messages)]

    def save_message(self, db: Session, role: str, content: str) -> Message:
        msg = Message(role=role, content=content)
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg

    def extract_action(self, text: str) -> Optional[dict]:
        match = re.search(r'\[JARVIS_ACTION:(\{.*?\})\]', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
        return None

    def clean_response(self, text: str) -> str:
        return re.sub(r'\[JARVIS_ACTION:\{.*?\}\]', '', text, flags=re.DOTALL).strip()

    def execute_action(self, db: Session, action: dict) -> Optional[str]:
        action_type = action.get("type")

        if action_type == "create_task":
            priority_map = {"high": Priority.high, "medium": Priority.medium, "low": Priority.low}
            task = Task(
                title=action.get("title", "無題のタスク"),
                description=action.get("description"),
                priority=priority_map.get(action.get("priority", "medium"), Priority.medium),
            )
            db.add(task)
            db.commit()
            db.refresh(task)
            return f"task_created:{task.id}"

        elif action_type == "complete_task":
            task_id = action.get("task_id")
            task = db.query(Task).filter(Task.id == task_id).first()
            if task:
                task.completed = True
                db.commit()
                return f"task_completed:{task_id}"

        elif action_type == "list_tasks":
            return "list_tasks"

        return None

    def chat(self, db: Session, user_input: str) -> dict:
        self.save_message(db, "user", user_input)
        history = self.get_history(db, limit=20)

        system = SYSTEM_PROMPT.format(datetime=datetime.now().strftime("%Y年%m月%d日 %H:%M"))

        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            system=system,
            messages=history,
        )

        raw_text = response.content[0].text
        action = self.extract_action(raw_text)
        clean_text = self.clean_response(raw_text)
        action_result = None

        if action:
            action_result = self.execute_action(db, action)

        self.save_message(db, "assistant", clean_text)

        return {
            "response": clean_text,
            "action": action,
            "action_result": action_result,
        }
