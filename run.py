#!/usr/bin/env python3
"""JARVIS バックエンド起動スクリプト"""
import uvicorn
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    print("=" * 50)
    print("  J.A.R.V.I.S. - Backend System")
    print("  Just A Rather Very Intelligent System")
    print("=" * 50)
    print("  http://localhost:8000")
    print("  API Docs: http://localhost:8000/docs")
    print("=" * 50)

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
