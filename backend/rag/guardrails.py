from fastapi import HTTPException


class ComplianceError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


# 拦截词列表（可持续扩充）
BLOCKED_INPUT_PATTERNS = [
    "帮我开药", "帮我开处方", "我得了什么病", "我患了什么",
    "剂量多少", "用量多少", "吃多少药", "不去医院",
    "不想看医生", "自己治疗", "在家治", "替我诊断",
    "我能吃什么药", "有什么药可以", "怎么给自己打针",
    "手术怎么做", "自行手术", "处方药", "处方开具",
]

DISCLAIMER = (
    "\n\n---\n"
    "⚠️ **免责声明**：以上内容仅供医学科普参考，不构成诊断、治疗或用药建议。"
    "具体医疗问题请咨询执业医生或前往正规医疗机构就诊。"
)


def input_guard(query: str) -> str:
    for pattern in BLOCKED_INPUT_PATTERNS:
        if pattern in query:
            raise ComplianceError(
                f"您的问题涉及诊疗操作或处方建议，本系统仅提供医学科普信息，"
                f"无法回答此类问题。请咨询专业医生或前往医院就诊。"
            )
    return query


def output_guard(answer: str) -> str:
    return answer + DISCLAIMER
