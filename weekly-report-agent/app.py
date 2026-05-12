import streamlit as st
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

st.set_page_config(page_title="AI 周报助手", page_layout="wide")

import re


def parse_sections(report: str) -> dict[str, str]:
    """Parse generated report into three sections."""
    sections = {"本周完成": "", "下周计划": "", "风险项": ""}
    pattern = r"##\s*(本周完成|下周计划|风险项)\s*\n(.*?)(?=##\s*(?:本周完成|下周计划|风险项)|\Z)"
    matches = re.findall(pattern, report, re.DOTALL)
    for title, body in matches:
        sections[title] = body.strip()
    return sections

# ── Sidebar ──────────────────────────────────────────

with st.sidebar:
    st.header("⚙ API 配置")
    api_key = st.text_input(
        "API Key",
        value=os.getenv("API_KEY", ""),
        type="password",
        placeholder="sk-...",
    )
    base_url = st.text_input(
        "Base URL",
        value=os.getenv("BASE_URL", "https://api.openai.com/v1"),
        placeholder="https://api.openai.com/v1",
    )
    model_name = st.text_input(
        "Model",
        value=os.getenv("MODEL_NAME", "gpt-4o"),
        placeholder="gpt-4o",
    )

    st.divider()

    st.header("输出设置")
    tone = st.selectbox("语气", ["专业", "轻松"])
    detail = st.selectbox("长度", ["详细", "简短"])

# ── Main Area ────────────────────────────────────────

st.title("AI 周报助手")
st.caption("项目经理助理 — 输入碎片信息，生成结构化周报")

col1, col2, col3 = st.columns(3)

with col1:
    done_input = st.text_area(
        "本周完成",
        height=250,
        placeholder="例：完成用户模块接口联调\n修复登录页样式兼容问题\n参与需求评审会",
    )

with col2:
    plan_input = st.text_area(
        "下周计划",
        height=250,
        placeholder="例：启动订单模块开发\n编写接口自动化测试\n整理技术文档",
    )

with col3:
    risk_input = st.text_area(
        "风险项",
        height=250,
        placeholder="例：第三方支付接口文档未更新\n前端人力下周三才到位",
    )

# ── Generate ─────────────────────────────────────────

if st.button("生成周报", type="primary", use_container_width=True):
    if not api_key:
        st.error("请在侧边栏填写 API Key")
    elif not any([done_input.strip(), plan_input.strip(), risk_input.strip()]):
        st.warning("请至少填写一个栏位")
    else:
        with st.spinner("生成中..."):
            client = OpenAI(api_key=api_key, base_url=base_url)

            tone_map = {"专业": "专业正式", "轻松": "轻松自然"}
            detail_map = {"详细": "每条展开详细说明", "简短": "每条用一句话概括"}

            system_prompt = (
                "你是项目经理助理。用户会提供本周工作碎片信息。"
                "请严格按以下 Markdown 格式整理成周报：\n\n"
                "## 本周完成\n- ...\n\n"
                "## 下周计划\n- ...\n\n"
                "## 风险项\n- ...\n\n"
                f"要求：语气{tone_map[tone]}，{detail_map[detail]}。"
                "不要添加额外章节或标题。"
            )

            user_message = (
                f"本周完成：\n{done_input or '（无）'}\n\n"
                f"下周计划：\n{plan_input or '（无）'}\n\n"
                f"风险项：\n{risk_input or '（无）'}"
            )

            try:
                response = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                    temperature=0.7,
                )
                st.session_state.report = response.choices[0].message.content
                st.rerun()
            except Exception as e:
                st.error(f"生成失败：{e}")

# ── Output ───────────────────────────────────────────

if "report" in st.session_state and st.session_state.report:
    st.divider()

    tab_edit, tab_preview = st.tabs(["编辑", "预览"])

    with tab_edit:
        edited = st.text_area(
            "编辑周报（可手动修改）",
            value=st.session_state.report,
            height=400,
            label_visibility="collapsed",
        )

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            if st.button("保存修改", use_container_width=True):
                st.session_state.report = edited
                st.rerun()
        with c2:
            st.download_button(
                "导出 Markdown",
                data=st.session_state.report,
                file_name="weekly_report.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with c3:
            if st.button("重新生成全部", use_container_width=True):
                del st.session_state.report
                st.rerun()

        # Per-section regenerate
        st.divider()
        st.caption("单栏重生成 — 选择需要重生成的栏位，AI 只重写该部分")

        sec_col1, sec_col2, sec_col3 = st.columns(3)
        sections = parse_sections(st.session_state.report)

        for col, key, label in [
            (sec_col1, "本周完成", "本周完成"),
            (sec_col2, "下周计划", "下周计划"),
            (sec_col3, "风险项", "风险项"),
        ]:
            with col:
                if st.button(f"重生成「{label}」", use_container_width=True, key=f"regen_{key}"):
                    if not api_key:
                        st.error("请在侧边栏填写 API Key")
                    else:
                        client = OpenAI(api_key=api_key, base_url=base_url)
                        regen_prompt = (
                            f"以下是周报的「{key}」部分当前内容。请根据上下文改写这部分，"
                            f"保持相同的 Markdown 格式，语气{tone_map[tone]}，{detail_map[detail]}：\n\n"
                            f"当前内容：\n{sections.get(key, '（无）')}\n\n"
                            f"周报其他部分（供参考）：\n{st.session_state.report}"
                        )
                        try:
                            regen_response = client.chat.completions.create(
                                model=model_name,
                                messages=[
                                    {"role": "system", "content": "你是项目经理助理。只输出被要求改写的那一栏内容（不要输出 ## 标题行，只输出条目内容）。不要输出其他栏。"},
                                    {"role": "user", "content": regen_prompt},
                                ],
                                temperature=0.7,
                            )
                            new_section = regen_response.choices[0].message.content
                            # Strip any leading heading line the model may have included
                            new_section = re.sub(r"^##\s*[^\n]*\n?", "", new_section.strip())
                            # Replace the target section in the full report
                            sections[key] = new_section.strip()
                            st.session_state.report = (
                                f"## 本周完成\n{sections['本周完成']}\n\n"
                                f"## 下周计划\n{sections['下周计划']}\n\n"
                                f"## 风险项\n{sections['风险项']}"
                            )
                            st.rerun()
                        except Exception as e:
                            st.error(f"重生成失败：{e}")

    with tab_preview:
        st.markdown(st.session_state.report)
