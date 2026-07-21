"""
医疗科普问答系统压力测试脚本（Locust）

使用方法：
1. 激活虚拟环境：healthy\Scripts\activate
2. 安装 Locust：pip install locust
3. 启动后端：python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
4. 运行测试：locust -f locustfile.py --host=http://localhost:8000
5. 浏览器打开：http://localhost:8089

警告：100并发会调用100次 DeepSeek API，建议先用10人测试！
"""

from locust import HttpUser, task, between
import random
import json


class MedicalQAUser(HttpUser):
    """模拟一个医疗科普问答用户"""

    # 每个用户在两次请求之间等待 1-3 秒
    wait_time = between(1, 3)

    def on_start(self):
        """用户启动时自动登录获取 token"""
        # 使用预设的测试账号（需要提前在数据库创建）
        login_data = {
            "username": "testuser",
            "password": "test123"
        }

        with self.client.post(
            "/api/auth/login",
            data=login_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            catch_response=True
        ) as resp:
            if resp.status_code == 200:
                data = resp.json()
                self.token = data.get("access_token")
                resp.success()
            else:
                self.token = None
                resp.failure(f"登录失败: {resp.status_code}")

    @task(5)
    def ask_medical_question(self):
        """主要任务：提问医疗问题（权重5，执行频率最高）"""
        if not self.token:
            return

        # 预设的测试问题池
        questions = [
            "糖尿病有哪些早期症状？",
            "高血压应该如何控制饮食？",
            "感冒和流感有什么区别？",
            "心肌梗死发作有哪些表现？",
            "如何预防心脏病？",
            "哮喘急性发作时怎么办？",
            "慢性肾病患者饮食上需要注意什么？",
            "烫伤后应该怎么紧急处理？",
        ]

        question = random.choice(questions)

        # 调用流式 RAG 接口
        with self.client.post(
            "/api/rag/stream",
            json={
                "query": question,
                "history": [],
                "extra_context": ""
            },
            headers={"Authorization": f"Bearer {self.token}"},
            stream=True,
            catch_response=True,
            name="/api/rag/stream (SSE)"  # Locust 报表里显示的名称
        ) as resp:
            if resp.status_code == 200:
                # 读取 SSE 流直到结束（模拟真实用户等待完整回答）
                chunk_count = 0
                for line in resp.iter_lines():
                    if line:
                        chunk_count += 1

                # 只要收到了数据块就算成功
                if chunk_count > 0:
                    resp.success()
                else:
                    resp.failure("SSE 流为空")
            elif resp.status_code == 400:
                # 合规拦截也算"正常"响应（系统按预期工作）
                resp.success()
            else:
                resp.failure(f"请求失败: {resp.status_code}")

    @task(1)
    def get_user_info(self):
        """次要任务：获取用户信息（权重1）"""
        if not self.token:
            return

        with self.client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {self.token}"},
            catch_response=True
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"获取用户信息失败: {resp.status_code}")


class AdminUser(HttpUser):
    """模拟管理员用户（可选，用于测试管理后台）"""

    wait_time = between(2, 5)

    def on_start(self):
        """管理员登录"""
        login_data = {
            "username": "admin",
            "password": "123456"  # 按实际管理员密码修改
        }

        with self.client.post(
            "/api/auth/login",
            data=login_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            catch_response=True
        ) as resp:
            if resp.status_code == 200:
                self.token = resp.json().get("access_token")
                resp.success()
            else:
                self.token = None
                resp.failure(f"管理员登录失败: {resp.status_code}")

    @task
    def get_stats(self):
        """获取系统统计数据"""
        if not self.token:
            return

        with self.client.get(
            "/api/admin/stats",
            headers={"Authorization": f"Bearer {self.token}"},
            catch_response=True
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"获取统计失败: {resp.status_code}")
