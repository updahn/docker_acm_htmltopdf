FROM registry.cn-hangzhou.aliyuncs.com/idymi/ubuntu:22.04

ARG DEBIAN_FRONTEND=noninteractive
ENV TZ=Asia/Shanghai
# 确保Python输出不被缓冲，让Docker logs能实时看到日志
ENV PYTHONUNBUFFERED=1
ENV PYTHONIOENCODING=UTF-8

# 更新软件包列表并安装 Python、pandoc、LaTeX 和字体依赖
RUN apt-get update && \
    apt-get install -y \
    python3.10 \
    python3-pip \
    pandoc \
    texlive-full \
    vim \
    fonts-wqy-microhei \
    ttf-mscorefonts-installer \
    fonts-noto \
    fonts-noto-cjk \
    fonts-noto-color-emoji \
    curl \
    unzip \
    cabextract \
    libwebp-dev \
    libjpeg-dev \
    libpng-dev \
    python3-dev && \
    apt-get autoremove -y && \
    apt-get autoclean

# 下载并安装 Microsoft 核心字体
RUN curl -L -o /tmp/courie32.exe https://downloads.sourceforge.net/corefonts/courie32.exe && \
    cabextract /tmp/courie32.exe -d /usr/share/fonts/truetype/msttcorefonts/ && \
    rm /tmp/courie32.exe

# 下载并安装 Libertinus 字体
RUN curl -L -O https://github.com/alerque/libertinus/releases/download/v7.040/Libertinus-7.040.zip && \
    unzip Libertinus-7.040.zip && \
    cp Libertinus-7.040/static/OTF/*.otf /usr/share/fonts/opentype/ && \
    rm -rf Libertinus-7.040 && \
    rm Libertinus-7.040.zip && \
    fc-cache -fv

# 设置工作目录
WORKDIR /app

# 更新 pip 到最新版本
RUN python3 -m pip install --upgrade pip

# 复制 Python 文件
COPY requirements.txt requirements.txt

# 安装 Python 依赖
RUN pip3 install -r requirements.txt

# 复制应用文件到工作目录
COPY . /app/

# 暴露端口
EXPOSE 80

# 使用gunicorn启动应用
CMD ["gunicorn", "--config", "gunicorn.conf.py", "app:application"]

