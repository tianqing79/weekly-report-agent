import streamlit as st
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

st.set_page_config(page_title="AI 周报助手", page_layout="wide")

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

        c1, c2, c3 = st.columns(3)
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

    with tab_preview:
        st.markdown(st.session_state.report)
