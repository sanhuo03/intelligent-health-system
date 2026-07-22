(function () {
    const THEMES = {
        light: {
            gradient: "linear-gradient(135deg, #c2ebd5 0%, #ddf5e8 50%, #c8e8f8 100%)",
            dots: "radial-gradient(circle, rgba(45,106,79,0.22) 1.5px, transparent 1.5px)",
            bgSvg: "/public/assets/generated/backgrounds/bg-01-light-login.svg",
        },
        dark: {
            gradient: "linear-gradient(135deg, #0d2d4a 0%, #0a3525 55%, #0e2040 100%)",
            dots: "radial-gradient(circle, rgba(0,191,165,0.35) 1.5px, transparent 1.5px)",
            bgSvg: "/public/assets/generated/backgrounds/bg-02-dark-login.svg",
        }
    };

    function getCurrentTheme() {
        return document.documentElement.classList.contains("dark") ? "dark" : "light";
    }

    // SVG as fixed <img> element — more reliable than CSS url() for SVGs with internal gradients
    function applyBgImage(src) {
        var el = document.getElementById("healthy-bg-img");
        if (!el) {
            el = document.createElement("img");
            el.id = "healthy-bg-img";
            el.setAttribute("aria-hidden", "true");
            el.style.cssText = "position:fixed;top:0;left:0;width:100vw;height:100vh;object-fit:cover;z-index:-1;pointer-events:none;";
            document.body.insertBefore(el, document.body.firstChild);
        }
        if (el.getAttribute("src") !== src) el.setAttribute("src", src);
    }

    function applyTheme(name) {
        var t = THEMES[name] || THEMES.light;
        applyBgImage(t.bgSvg);

        var style = document.getElementById("healthy-theme-style") || (function () {
            var s = document.createElement("style");
            s.id = "healthy-theme-style";
            document.head.appendChild(s);
            return s;
        })();

        var darkCSS = name === "dark" ? `
            body, body * { color: #e0f7fa !important; }
            .bg-background { background-color: rgba(10,25,42,0.38) !important; }
            .bg-card { background-color: rgba(10,28,48,0.82) !important; }
            .bg-sidebar, [data-sidebar] { background-color: rgba(8,20,36,0.80) !important; }
            table, thead, tbody, tr, td, th { background-color: rgba(10,25,38,0.90) !important; border-color: rgba(0,191,165,0.20) !important; color: #e0f7fa !important; }
            [class*="message"],[class*="step"],[class*="MuiPaper-root"],[class*="MuiCard"] { background-color: rgba(12,30,44,0.85) !important; border-color: rgba(0,191,165,0.20) !important; }
            .sticky.bottom-0, .sticky.bottom-0 > *, #chat-input, #chat-input > * { background: transparent !important; background-color: transparent !important; }
            #chat-input { background: rgba(0,191,165,0.07) !important; border: 1px solid rgba(0,191,165,0.22) !important; border-radius: 14px !important; }
            textarea, [contenteditable] { background: transparent !important; color: #e0f7fa !important; padding-top: 10px !important; padding-bottom: 10px !important; }
            #upload-button-input { color: #52b788 !important; }
            #upload-button-input svg { color: #52b788 !important; }
            header, header * { color: #e0f7fa !important; }
            code, pre { background: rgba(0,191,165,0.10) !important; color: #00e5cc !important; }
            strong, b { color: #00e5cc !important; }
            .min-h-svh > div:first-child { background: rgba(8,20,34,0.93) !important; border-right: 1px solid rgba(0,191,165,0.15) !important; }
            .min-h-svh > div:last-child:not(:first-child) { background: rgba(5,12,25,0.72) !important; }
            [role="dialog"], [role="alertdialog"],
            [role="dialog"] *, [role="alertdialog"] * { background-color: #0a1e2e !important; }
            [role="dialog"] > div, [role="dialog"] > div > div,
            [role="alertdialog"] > div, [role="alertdialog"] > div > div,
            [role="dialog"] .bg-background, [role="dialog"] .bg-card,
            [role="alertdialog"] .bg-background, [role="alertdialog"] .bg-card,
            [data-radix-dialog-content], [data-radix-alert-dialog-content],
            div[data-state="open"][role="dialog"], div[data-state="open"][role="alertdialog"] {
                background-color: #0c1e30 !important;
                border-color: rgba(0,191,165,0.25) !important;
                opacity: 1 !important;
            }
            [role="dialog"] button, [role="dialog"] input, [role="dialog"] textarea,
            [role="alertdialog"] button, [role="alertdialog"] input {
                background-color: rgba(0,191,165,0.15) !important;
            }` : `
            body { color: #1a2e22 !important; }
            strong, b { color: #2d6a4f !important; }
            code, pre { background: rgba(82,183,136,0.10) !important; color: #2d6a4f !important; }
            .bg-background { background-color: transparent !important; }
            .bg-card { background-color: rgba(255,255,255,0.88) !important; }
            .bg-sidebar, [data-sidebar] { background-color: rgba(255,255,255,0.85) !important; }
            .sticky.bottom-0, .sticky.bottom-0 > *, #chat-input, #chat-input > * { background: transparent !important; background-color: transparent !important; }
            #chat-input { background: rgba(45,106,79,0.08) !important; border: 1px solid rgba(45,106,79,0.25) !important; border-radius: 14px !important; }
            textarea, [contenteditable] { background: transparent !important; border: none !important; box-shadow: none !important; outline: none !important; color: #1a3a28 !important; padding-top: 10px !important; padding-bottom: 10px !important; }
            #upload-button-input { background: rgba(82,183,136,0.20) !important; border: 1.5px solid rgba(45,106,79,0.45) !important; border-radius: 8px !important; color: #2d6a4f !important; }
            #upload-button-input svg { color: #2d6a4f !important; opacity: 1 !important; }
            .min-h-svh > div:first-child { background: rgba(255,255,255,0.88) !important; border-right: 1px solid rgba(82,183,136,0.20) !important; }
            .min-h-svh > div:last-child:not(:first-child) { background: rgba(255,255,255,0.40) !important; }
            [role="dialog"], [role="alertdialog"],
            [role="dialog"] *, [role="alertdialog"] * { background-color: #e8f5ed !important; }
            [role="dialog"] > div, [role="dialog"] > div > div,
            [role="alertdialog"] > div, [role="alertdialog"] > div > div,
            [role="dialog"] .bg-background, [role="dialog"] .bg-card,
            [role="alertdialog"] .bg-background, [role="alertdialog"] .bg-card,
            [data-radix-dialog-content], [data-radix-alert-dialog-content],
            div[data-state="open"][role="dialog"], div[data-state="open"][role="alertdialog"] {
                background-color: #f0fbf5 !important;
                border-color: rgba(82,183,136,0.30) !important;
                opacity: 1 !important;
            }
            [role="dialog"] button, [role="dialog"] input,
            [role="alertdialog"] button, [role="alertdialog"] input {
                background-color: rgba(82,183,136,0.20) !important;
            }
            #email::placeholder { color: #a0c4ae !important; }
            #password::placeholder { color: #a0c4ae !important; }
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
            body, #root { background: transparent !important; min-height: 100vh; }
            ${darkCSS}
            a[href*="chainlit.io"], a[href*="chainlit"] { display: none !important; }
        `;
    }

    // ---- Login page customization ----
    let _loginSetupDone = false;
    function setupLoginUI() {
        if (_loginSetupDone) return;
        // Guard: only run on login page where the email field exists
        if (!document.getElementById("email")) return;

        // Replace top-left logo with spark-chat icon
        const logoArea = document.querySelector("div.flex.justify-center.gap-2, div.flex.justify-center.gap-2.md\\:justify-start");
        if (logoArea && !logoArea.dataset.medCustom) {
            logoArea.dataset.medCustom = "1";
            logoArea.innerHTML =
                '<div style="display:flex;align-items:center;gap:10px">' +
                  '<img src="/public/assets/generated/icons/icon-v4-01-spark-chat-plus.svg" style="width:52px;height:52px;object-fit:contain" />' +
                  '<div>' +
                    '<div style="font-weight:700;font-size:20px;color:#2d6a4f;line-height:1.2">医疗科普助手</div>' +
                    '<div style="font-size:11px;color:#52514e;margin-top:2px">Medical Knowledge Q&amp;A System</div>' +
                  '</div>' +
                '</div>';
        }

        // Replace right-side panel with care-companion illustration
        const form = document.querySelector("form");
        if (form) {
            let container = form.parentElement;
            while (container && container.children.length < 2) container = container.parentElement;
            if (container) {
                for (var i = 0; i < container.children.length; i++) {
                    var panel = container.children[i];
                    if (!panel.contains(form) && !panel.dataset.medReplaced) {
                        panel.dataset.medReplaced = "1";
                        panel.style.cssText = "background:url('/public/assets/generated/login/login-01-care-companion.svg') center/cover no-repeat;overflow:hidden;";
                        while (panel.firstChild) panel.removeChild(panel.firstChild);
                        break;
                    }
                }
            }
        }

        const emailInput = document.getElementById("email");
        if (emailInput && emailInput.placeholder.includes("example")) {
            emailInput.placeholder = "请输入账号";
        }

        const submitBtn = document.querySelector("button[type='submit']");
        if (submitBtn && !document.getElementById("reg-link-row")) {
            const row = document.createElement("p");
            row.id = "reg-link-row";
            row.style.cssText = "text-align:center;font-size:13px;margin-top:6px;color:#52514e;";
            row.innerHTML =
                // L-1 修复：注册链接改用动态端口，适配 Docker 和远程访问场景
                var registerUrl = window.location.protocol + '//' + window.location.hostname + ':8000/register';
                '还没有账号？<a href="' + registerUrl + '" ' +
                'style="color:#2d6a4f;font-weight:600;text-decoration:underline;margin-left:4px">' +
                '立即注册</a>';
            submitBtn.parentNode.insertBefore(row, submitBtn.nextSibling);
            _loginSetupDone = true;
        }
    }

    let _lastTheme = null;
    const _themeObserver = new MutationObserver(() => {
        const current = getCurrentTheme();
        if (current !== _lastTheme) {
            _lastTheme = current;
            applyTheme(current);
        }
    });

    const _domObserver = new MutationObserver(() => { setupLoginUI(); });

    function init() {
        if (document.body && document.head) {
            _lastTheme = getCurrentTheme();
            applyTheme(_lastTheme);
            setupLoginUI();
            _themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
            _domObserver.observe(document.body, { childList: true, subtree: true });

            // 删除确认对话框关闭时刷新页面（解决侧边栏不更新的问题）
            // Chainlit 删除按钮的 textContent 为空，无法通过按钮文字判断用户点了确认还是取消。
            // 改为监听 DOM 移除事件：当包含"确认删除"文字的弹窗容器节点从 DOM 中消失时，
            // 说明对话框已关闭（无论确认还是取消），延迟 600ms 等后端处理完成后刷新侧边栏。
            var _reloadPending = false;
            new MutationObserver(function(mutations) {
                if (_reloadPending) return;
                for (var i = 0; i < mutations.length; i++) {
                    var removed = mutations[i].removedNodes;
                    for (var j = 0; j < removed.length; j++) {
                        var node = removed[j];
                        if (node.nodeType === 1 && (node.textContent || '').includes('确认删除')) {
                            _reloadPending = true;
                            setTimeout(function() { window.location.reload(); }, 600);
                            return;
                        }
                    }
                }
            }).observe(document.body, { childList: true, subtree: true });
        } else {
            setTimeout(init, 80);
        }
    }

    document.readyState === "loading"
        ? document.addEventListener("DOMContentLoaded", init)
        : init();
})();
