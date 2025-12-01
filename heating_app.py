import streamlit as st
import pandas as pd
from datetime import datetime
import io

# ================= 配置页面 =================
st.set_page_config(page_title="供热阀门管理与日报系统", layout="wide")

# ================= 模拟数据加载 (基于您的PDF内容) =================
# 为了演示，如果用户没有上传文件，我们使用您提供的部分PDF数据作为初始数据
def load_demo_data():
    data = {
        "序号": ["57429", "57430", "57431", "57448", "57548", "57615"],
        "小区": ["和平新村", "和平新村", "和平新村", "和平新村", "和平新村", "和平新村"],
        "楼": ["1", "1", "1", "3", "16", "26"],
        "单元": ["1", "1", "1", "1", "1", "3"],
        "室": ["101", "103", "201", "103", "101", "503"],
        "客户卡号": ["000059915", "000059913", "000059912", "000248739", "000025368", "000249113"],
        "制阀位": ["室外", "室外", "室外", "室外", "室外", "室外"],
        "用热状态": ["报停", "报停", "报停", "关停", "关停", "报停"]
    }
    return pd.DataFrame(data)

# ================= 初始化 Session State (保持数据状态) =================
if 'df' not in st.session_state:
    st.session_state.df = load_demo_data()
    # 初始化新增的列 (如果不存在)
    new_cols = ['打卡时间', '操作人', '阀门操作方式', '备注']
    for col in new_cols:
        if col not in st.session_state.df.columns:
            st.session_state.df[col] = ""

# ================= 侧边栏：功能导航 =================
st.sidebar.title("🛠️ 工作台导航")
app_mode = st.sidebar.radio("选择功能", ["📊 数据概览与上传", "📝 任务录入与打卡", "📥 下载日报"])

# ================= 模块 1: 数据概览与上传 =================
if app_mode == "📊 数据概览与上传":
    st.title("📂 数据管理中心")

    # 文件上传区
    uploaded_file = st.file_uploader("上传 Excel 任务单 (覆盖当前数据)", type=['xlsx', 'xls'])
    if uploaded_file is not None:
        try:
            df_uploaded = pd.read_excel(uploaded_file)
            # 确保包含基础列，如果不包含新增列则添加
            new_cols = ['打卡时间', '操作人', '阀门操作方式', '备注']
            for col in new_cols:
                if col not in df_uploaded.columns:
                    df_uploaded[col] = ""
            st.session_state.df = df_uploaded.astype(str) # 统一转为字符防止报错
            st.success("数据上传成功！")
        except Exception as e:
            st.error(f"文件读取失败: {e}")

    # 数据看板
    st.markdown("### 📊 实时状态看板")
    col1, col2, col3 = st.columns(3)
    total_count = len(st.session_state.df)
    
    # 计算已打卡数量 (打卡时间不为空)
    worked_count = len(st.session_state.df[st.session_state.df['打卡时间'] != ""])
    
    col1.metric("总户数", total_count)
    col2.metric("今日已处理", worked_count)
    col3.metric("完成率", f"{(worked_count/total_count)*100:.1f}%" if total_count > 0 else "0%")

    # 展示数据表
    st.markdown("### 📋 详细数据表")
    st.dataframe(st.session_state.df, use_container_width=True)

# ================= 模块 2: 任务录入与打卡 =================
elif app_mode == "📝 任务录入与打卡":
    st.title("🔧 现场作业录入")
    
    df = st.session_state.df

    # 筛选器：帮助快速找到住户
    col_filter1, col_filter2 = st.columns(2)
    with col_filter1:
        selected_building = st.selectbox("选择楼号", ["全部"] + list(df['楼'].unique()))
    
    filtered_df = df if selected_building == "全部" else df[df['楼'] == selected_building]
    
    with col_filter2:
        # 显示格式：单元-室 (状态)
        options = filtered_df.index.astype(str) + " | " + filtered_df['单元'] + "-" + filtered_df['室'] + " (" + filtered_df['用热状态'] + ")"
        selected_option = st.selectbox("选择住户 (格式: 索引 | 单元-室)", options)

    if selected_option:
        # 获取选中的行索引
        selected_index = int(selected_option.split(" | ")[0])
        current_row = df.loc[selected_index]

        st.info(f"正在操作：**{current_row['小区']} {current_row['楼']}号楼 {current_row['单元']}单元 {current_row['室']}室**")
        
        with st.form("entry_form"):
            col_input1, col_input2 = st.columns(2)
            with col_input1:
                operator = st.text_input("操作人姓名", value="张三")
                valve_status = st.selectbox("阀门操作方式", ["NFC感应", "手动开关", "无需操作", "异常无法操作"])
            with col_input2:
                check_time = st.text_input("打卡时间", value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                note = st.text_input("备注 (可选)", placeholder="如：阀门生锈...")

            submitted = st.form_submit_button("✅ 确认打卡并保存")

            if submitted:
                # 更新 Session State 中的数据
                st.session_state.df.at[selected_index, '打卡时间'] = check_time
                st.session_state.df.at[selected_index, '操作人'] = operator
                st.session_state.df.at[selected_index, '阀门操作方式'] = valve_status
                st.session_state.df.at[selected_index, '备注'] = note
                st.success("录入成功！请继续下一户。")
                st.rerun() # 刷新页面显示最新状态

# ================= 模块 3: 下载日报 =================
elif app_mode == "📥 下载日报":
    st.title("📥 导出日报")
    st.write("作业完成后，请在此下载最新的 Excel 表格。")

    # 将 dataframe 转换为 excel 字节流
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        st.session_state.df.to_excel(writer, index=False, sheet_name='Sheet1')
    
    data_xlsx = output.getvalue()

    file_name = f"供热作业日报_{datetime.now().strftime('%Y%m%d')}.xlsx"
    
    st.download_button(
        label="📥 下载 Excel 日报文件",
        data=data_xlsx,
        file_name=file_name,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    st.markdown("---")
    st.markdown("### 预览即将导出的数据：")
    st.dataframe(st.session_state.df)