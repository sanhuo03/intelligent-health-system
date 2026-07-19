(function () {
    const STORAGE_KEY = "healthy_theme";

    const THEMES = {
        light: {
            gradient: "linear-gradient(135deg, #dff2e8 0%, #edf7f1 50%, #e3f0f9 100%)",
            dots: "radial-gradient(circle, rgba(45,106,79,0.18) 1.5px, transparent 1.5px)",
            icon: "🌙",
            title: "切换到深色主题",
        },
        dark: {
            gradient: "linear-gradient(135deg, #071520 0%, #0c1e2c 50%, #081e1a 100%)",
            dots: "radial-gradient(circle, rgba(0,191,165,0.20) 1.5px, transparent 1.5px)",
            icon: "☀️",
            title: "切换到浅色主题",
        }
    };

    function getTheme() { return localStorage.getItem(STORAGE_KEY) || "light"; }

    function applyTheme(name) {
        const t = THEMES[name];

        const style = document.getElementById("healthy-theme-style") || (() => {
            const s = document.createElement("style");
            s.id = "healthy-theme-style";
            document.head.appendChild(s);
            return s;
        })();

        // 只动 html 和 #root，其他组件完全不碰
        const darkTextCSS = name === "dark" ? `
            /* 深色模式：强制所有文字改为浅色 */
            body, body * {
                color: #e0f7fa !important;
            }
            /* 消息卡片背景改深色 */
            [class*="MuiPaper-root"],
            [class*="MuiCard"],
            [class*="message"],
            [class*="step"] {
                background-color: rgba(12, 30, 44, 0.85) !important;
                border-color: rgba(0,191,165,0.20) !important;
            }
            /* 表格背景深色 */
            table, thead, tbody, tr, td, th {
                background-color: rgba(10,25,38,0.90) !important;
                border-color: rgba(0,191,165,0.20) !important;
                color: #e0f7fa !important;
            }
            /* 输入框 + 外层容器一起变深 */
            textarea, [contenteditable], input,
            [class*="inputArea"], [class*="InputArea"],
            [class*="input-bar"], [class*="MessageInput"],
            [class*="inputBox"], [class*="chatInput"],
            textarea ~ div, textarea + div {
                background: rgba(10,25,38,0.88) !important;
                color: #e0f7fa !important;
                border-color: rgba(0,191,165,0.30) !important;
            }
            /* 头部栏 */
            header, header * { color: #e0f7fa !important; }
            /* 代码 */
            code, pre { background: rgba(0,191,165,0.10) !important; color: #00e5cc !important; }
            strong, b { color: #00e5cc !important; }
        ` : `
            /* 浅色模式：确保文字为深色 */
            body { color: #1a2e22 !important; }
            strong, b { color: #2d6a4f !important; }
            code, pre { background: rgba(82,183,136,0.10) !important; color: #2d6a4f !important; }
            /* 内层 textarea 透明无边框，与外层容器融合 */
            textarea, [contenteditable] {
                background: transparent !important;
                border: none !important;
                box-shadow: none !important;
                outline: none !important;
                color: #1a2e22 !important;
            }
        `;

        style.textContent = `
            html {
                background:
                    ${t.dots},
                    ${t.gradient} !important;
                background-size: 32px 32px, cover !important;
                background-attachment: fixed, fixed !important;
                min-height: 100vh;
            }
            body {
                background: transparent !important;
                min-height: 100vh;
            }
            #root {
                background: transparent !important;
                min-height: 100vh;
            }
            ${darkTextCSS}

            /* 隐藏底部 Chainlit 版权栏 */
            a[href*="chainlit.io"],
            a[href*="chainlit"] {
                display: none !important;
            }
        `;

        if (btn) { btn.textContent = t.icon; btn.title = t.title; }
        localStorage.setItem(STORAGE_KEY, name);
    }

    const btn = document.createElement("button");
    btn.id = "theme-toggle-btn";
    Object.assign(btn.style, {
        position: "fixed", top: "11px", right: "14px", zIndex: "99999",
        width: "34px", height: "34px", borderRadius: "50%",
        border: "1.5px solid #52b788", background: "rgba(255,255,255,0.85)",
        cursor: "pointer", fontSize: "17px",
        boxShadow: "0 2px 8px rgba(0,0,0,0.12)", transition: "all 0.25s",
        lineHeight: "1", display: "flex", alignItems: "center", justifyContent: "center"
    });
    btn.onmouseenter = () => { btn.style.transform = "scale(1.18) rotate(18deg)"; };
    btn.onmouseleave = () => { btn.style.transform = ""; };
    btn.addEventListener("click", () => applyTheme(getTheme() === "dark" ? "light" : "dark"));

    function init() {
        if (document.body && document.head) {
            document.body.appendChild(btn);
            applyTheme(getTheme());
        } else {
            setTimeout(init, 80);
        }
    }

    document.readyState === "loading"
        ? document.addEventListener("DOMContentLoaded", init)
        : init();
})();
