# -*- coding: utf-8 -*-
"""
Internationalization (i18n) module for language switching.
Provides internationalization support for Chinese and English text.
"""

import logging

logger = logging.getLogger(__name__)

# Internationalization dictionary
I18N_DICT = {
    "cover": {
        "contest_type": {"zh": "正式赛", "en": "Official Contest"},
        "warning_text": {
            "zh": "请不要在比赛开始前翻阅试题册。",
            "en": "Please DO NOT open the problem set before the contest starts.",
        },
        "host_org_title": {"zh": "主办单位", "en": "Host Organization"},
        "organizing_org_title": {"zh": "承办单位", "en": "Organizing Organization"},
    },
    "problems": {
        "title": {"zh": "题目概况", "en": "Problem Overview"},
        "table_header_id": {"zh": "题号", "en": "ID"},
        "table_header_title": {"zh": "题目名", "en": "Problem Title"},
        "table_header_time": {"zh": "时间限制", "en": "Time Limit"},
        "table_header_memory": {"zh": "空间限制", "en": "Memory Limit"},
        "footer_line1_template": {
            "zh": "本试题册共 {count} 题。",
            "en": "This problem set contains {count} problems.",
        },
        "footer_line2": {
            "zh": "如果您的试题册不完整，请立即通知监考官。",
            "en": "If your problem set is incomplete, please notify the invigilator immediately.",
        },
    },
    "problem_fields": {
        "timeLimit": {"zh": "时间限制", "en": "Time Limit"},
        "memoryLimit": {"zh": "空间限制", "en": "Memory Limit"},
        "description": {"zh": "问题描述", "en": "Description"},
        "input": {"zh": "输入格式", "en": "Input"},
        "output": {"zh": "输出格式", "en": "Output"},
        "hint": {"zh": "补充", "en": "Hint"},
        "examples": {"zh": "样例", "en": "Examples"},
        "selections": {"zh": "选项", "en": "Selections"},
    },
    "examples": {
        "input": {"zh": "输入", "en": "Input"},
        "output": {"zh": "输出", "en": "Output"},
    },
}


def get_i18n_text(category: str, key: str, use_chinese: bool = True) -> str:
    """
    Get internationalized text for a given category and key.

    Args:
        category: The category of the text (e.g., 'cover', 'problems')
        key: The specific text key to retrieve
        use_chinese: Whether to use Chinese text (True) or English (False)

    Returns:
        The internationalized text string, or empty string if not found
    """
    lang = "zh" if use_chinese else "en"
    return I18N_DICT.get(category, {}).get(key, {}).get(lang, "")


def get_all_i18n_categories() -> list:
    """Get all available i18n categories."""
    return list(I18N_DICT.keys())


def get_i18n_keys_by_category(category: str) -> list:
    """Get all keys available in a specific category."""
    return list(I18N_DICT.get(category, {}).keys())
