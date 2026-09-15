#!/bin/bash

#quit when there is error
set -euo pipefail   # 出错 / 引用未定义变量 / 管道中间失败，都立即退出

# 日志函数
log() { echo -e "[$(date '+%F %T')] [INFO] $1"; }
err() { echo -e "[$(date '+%F %T')] [ERROR] $1"; }

# 出错时打印可读的错误信息并强制退出
error_exit() {
    trap - ERR           # 避免错误处理中再次触发错误处理
    err "✖ 命令执行失败"
    err "  出错命令: $BASH_COMMAND"
    err "  出错位置: ${BASH_SOURCE[1]} 第 ${BASH_LINENO[0]} 行附近"
    err "  提示: 根据上方报错排查问题后重新运行本脚本 (本脚本可安全重复执行)"
    exit 1
}
trap error_exit ERR

# 手动终止：给出明确原因后退出
die() {
    err "✖ $1"
    exit 1
}

# 可选参数: Git 用户名和邮箱（用法: ./脚本名 "名字" "邮箱"）
GIT_NAME="${1:-}"
GIT_EMAIL="${2:-}"

# 检测包管理器，生成对应命令（支持 apt / apk）
detect_pkg_manager() {
    if command -v apt >/dev/null 2>&1; then
        PM="apt"
        PM_UPDATE="sudo apt update"
        PM_UPGRADE="sudo apt upgrade -y"
        PM_INSTALL="sudo apt install -y"
    elif command -v apk >/dev/null 2>&1; then
        # 注意: Alpine 默认以 root 登录，若没装 sudo 需先 apk add sudo，或去掉脚本里的 sudo
        PM="apk"
        PM_UPDATE="sudo apk update"
        PM_UPGRADE="sudo apk upgrade"
        PM_INSTALL="sudo apk add"
    else
        die "未检测到支持的包管理器 (支持: apt / apk)"
    fi
    log "检测到包管理器: $PM"
}

# 按包管理器取包名: pkg_name <apt 包名> <apk 包名>
pkg_name() {
    case "$PM" in
        apt) echo "$1" ;;
        apk) echo "$2" ;;
        *)   echo "$1" ;;   # 兜底
    esac
}

detect_pkg_manager

log "========== 开始配置环境 =========="

#environment setting bash
log "第 1 步: 更新软件源"
$PM_UPDATE
log "第 1 步完成 ✓"




# 创建常用目录
log "第 2 步: 创建常用目录 (~/workspace ~/bin ~/.config)"
mkdir -p "$HOME/workspace" "$HOME/bin" "$HOME/.config"
log "第 2 步完成 ✓"

# 检查并安装工具
# 用法: install_if_missing <检查的命令> <对应的包名>
install_if_missing() {
    if command -v "$1" >/dev/null 2>&1; then
        log "✔ $1 已安装，跳过"
    else
        log "✖ 未检测到 $1，开始安装 $2"
        $PM_INSTALL "$2"
        log "✔ $2 安装完成"
    fi
}




# 从 Docker 官方源安装 docker-ce 社区版（仅 apt 环境调用）
DOCKER_REPO_URL="https://mirrors.tuna.tsinghua.edu.cn/docker-ce/linux/ubuntu"   # 国内网络可换成清华/阿里镜像
install_docker_ce() {
    log "添加 Docker 官方 GPG 密钥"
    $PM_INSTALL ca-certificates curl
    sudo install -m 0755 -d /etc/apt/keyrings
    sudo curl -fsSL "$DOCKER_REPO_URL/gpg" -o /etc/apt/keyrings/docker.asc
    sudo chmod a+r /etc/apt/keyrings/docker.asc

    log "添加 Docker 官方软件源"
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] $DOCKER_REPO_URL $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null

    log "安装 docker-ce (社区版)"
    $PM_UPDATE
    $PM_INSTALL docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    log "✔ Docker CE 安装完成"
}


#basic tool
log "第 3 步: 检查并安装常用工具"
install_if_missing git     "$(pkg_name git git)"
install_if_missing python3 "$(pkg_name python3 python3)"
if [ "$PM" = apt ]; then
    # python-is-python3 是 Debian/Ubuntu 专属包
    install_if_missing python python-is-python3
else
    log "跳过 python 命令配置 (python-is-python3 仅 Debian/Ubuntu 有)"
fi
install_if_missing gcc     "$(pkg_name gcc gcc)"

# docker 特殊处理: apt 走官方源装 docker-ce，apk 用社区仓库
if command -v docker >/dev/null 2>&1; then
    log "✔ docker 已安装，跳过"
elif [ "$PM" = apt ]; then
    log "✖ 未检测到 docker，从 Docker 官方源安装 docker-ce (社区版)"
    install_docker_ce
else
    install_if_missing docker docker
fi

install_if_missing curl    "$(pkg_name curl curl)"
install_if_missing tree    "$(pkg_name tree tree)"
install_if_missing vim     "$(pkg_name vim vim)"





log "第 4 步: 检查并安装其他工具"
install_if_missing sshd      "$(pkg_name openssh-server openssh)"
install_if_missing fastfetch "$(pkg_name fastfetch fastfetch)"





# 配置 ~/.bashrc：PATH 和实用别名
log "第 5 步: 配置 ~/.bashrc (PATH + 别名)"
if grep -q 'custom-env-setup' "$HOME/.bashrc"; then
    log "✔ .bashrc 已配置过，跳过"
else
    {
        echo ""
        echo "# >>> custom-env-setup >>>"
        echo "# 自定义 PATH：优先使用 ~/bin 中的脚本"
        echo 'export PATH="$HOME/bin:$PATH"'
        echo ""
        echo "# 实用别名"
        echo "alias ll='ls -alF'"
        echo "alias la='ls -A'"
        echo "alias gs='git status'"
        echo "alias update='$PM_UPDATE && $PM_UPGRADE'"
        echo "# <<< custom-env-setup <<<"
    } >> "$HOME/.bashrc"
    log "✔ 已写入 ~/.bashrc (重新登录或执行 source ~/.bashrc 生效)"
fi





# 配置 Git 用户信息（参数传入或交互询问）
log "第 6 步: 配置 Git 用户信息"
configure_git=no
if [ -n "$GIT_NAME" ] && [ -n "$GIT_EMAIL" ]; then
    # 两个参数都给了，直接配置
    configure_git=yes
    log "使用参数传入的身份: $GIT_NAME <$GIT_EMAIL>"
elif [ -z "$GIT_NAME" ] && [ -z "$GIT_EMAIL" ]; then
    # 没给参数，询问用户是否配置
    read -rp "是否配置 Git 用户信息? [y/N] " answer
    case "$answer" in
        [yY] | [yY][eE][sS]) configure_git=yes ;;
        *) log "跳过 Git 用户配置" ;;
    esac
else
    # 只给了一个参数，补充询问缺的那个
    configure_git=yes
fi

if [ "$configure_git" = yes ]; then
    [ -z "$GIT_NAME" ]  && read -rp "请输入 Git 用户名: " GIT_NAME
    [ -z "$GIT_EMAIL" ] && read -rp "请输入 Git 邮箱: " GIT_EMAIL
    git config --global user.name "$GIT_NAME"
    git config --global user.email "$GIT_EMAIL"
    log "✔ Git 身份配置完成: $(git config --global user.name) <$(git config --global user.email)>"
fi




#update
log "第 7 步: 再次刷新软件源"
$PM_UPDATE





# 验证
log "第 8 步: 验证安装结果"
missing=0
# python 命令仅 Debian/Ubuntu 会配置，其他发行版不检查
check_cmds="git python3 gcc docker curl tree vim sshd fastfetch"
[ "$PM" = apt ] && check_cmds="$check_cmds python"
for cmd in $check_cmds; do
    if command -v "$cmd" >/dev/null 2>&1; then
        log "✔ $cmd 就绪: $(command -v "$cmd")"
    else
        log "✖ $cmd 缺失"
        missing=1
    fi
done
if [ "$missing" -ne 0 ]; then
    die "部分工具未安装成功，请查看上方 ✖ 标记后手动处理"
fi

log "========== 全部配置完成 ヽ(✿ﾟ▽ﾟ)ノ =========="
