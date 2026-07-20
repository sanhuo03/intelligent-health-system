(function () {
    const THEMES = {
        light: {
            gradient: "linear-gradient(135deg, #c2ebd5 0%, #ddf5e8 50%, #c8e8f8 100%)",
            dots: "radial-gradient(circle, rgba(45,106,79,0.22) 1.5px, transparent 1.5px)",
        },
        dark: {
            gradient: "linear-gradient(135deg, #0d2d4a 0%, #0a3525 55%, #0e2040 100%)",
            dots: "radial-gradient(circle, rgba(0,191,165,0.35) 1.5px, transparent 1.5px)",
        }
    };

    // Read theme directly from <html> class (Chainlit owns this)
    function getCurrentTheme() {
        return document.documentElement.classList.contains("dark") ? "dark" : "light";
    }

    function applyTheme(name) {
        const t = THEMES[name] || THEMES.light;

        const style = document.getElementById("healthy-theme-style") || (() => {
            const s = document.createElement("style");
            s.id = "healthy-theme-style";
            document.head.appendChild(s);
            return s;
        })();

        const darkCSS = name === "dark" ? `
            body, body * { color: #e0f7fa !important; }

            .bg-background { background-color: rgba(10,25,42,0.38) !important; }
            .bg-card { background-color: rgba(10,28,48,0.82) !important; }
            .bg-sidebar, [data-sidebar] { background-color: rgba(8,20,36,0.80) !important; }

            table, thead, tbody, tr, td, th {
                background-color: rgba(10,25,38,0.90) !important;
                border-color: rgba(0,191,165,0.20) !important;
                color: #e0f7fa !important;
            }
            [class*="message"],[class*="step"],[class*="MuiPaper-root"],[class*="MuiCard"] {
                background-color: rgba(12,30,44,0.85) !important;
                border-color: rgba(0,191,165,0.20) !important;
            }
            .sticky.bottom-0,
            .sticky.bottom-0 > *,
            #chat-input,
            #chat-input > * {
                background: transparent !important;
                background-color: transparent !important;
            }
            #chat-input {
                background: rgba(0,191,165,0.07) !important;
                border: 1px solid rgba(0,191,165,0.22) !important;
                border-radius: 14px !important;
            }
            textarea, [contenteditable] {
                background: transparent !important;
                color: #e0f7fa !important;
                padding-top: 10px !important;
                padding-bottom: 10px !important;
            }
            #upload-button-input { color: #52b788 !important; }
            #upload-button-input svg { color: #52b788 !important; }
            header, header * { color: #e0f7fa !important; }
            code, pre { background: rgba(0,191,165,0.10) !important; color: #00e5cc !important; }
            strong, b { color: #00e5cc !important; }

            .min-h-svh > div:first-child {
                background: rgba(8,20,34,0.93) !important;
                border-right: 1px solid rgba(0,191,165,0.15) !important;
            }
            .min-h-svh > div:last-child:not(:first-child) {
                background: linear-gradient(160deg, #0a2040 0%, #071a30 50%, #081e18 100%) !important;
            }
        ` : `
            body { color: #1a2e22 !important; }
            strong, b { color: #2d6a4f !important; }
            code, pre { background: rgba(82,183,136,0.10) !important; color: #2d6a4f !important; }

            .bg-background { background-color: transparent !important; }
            .bg-card { background-color: rgba(255,255,255,0.88) !important; }
            .bg-sidebar, [data-sidebar] { background-color: rgba(255,255,255,0.85) !important; }

            .sticky.bottom-0,
            .sticky.bottom-0 > *,
            #chat-input,
            #chat-input > * {
                background: transparent !important;
                background-color: transparent !important;
            }
            #chat-input {
                background: rgba(45,106,79,0.08) !important;
                border: 1px solid rgba(45,106,79,0.25) !important;
                border-radius: 14px !important;
            }
            textarea, [contenteditable] {
                background: transparent !important;
                border: none !important;
                box-shadow: none !important;
                outline: none !important;
                color: #1a3a28 !important;
                padding-top: 10px !important;
                padding-bottom: 10px !important;
            }
            #upload-button-input {
                background: rgba(82,183,136,0.20) !important;
                border: 1.5px solid rgba(45,106,79,0.45) !important;
                border-radius: 8px !important;
                color: #2d6a4f !important;
            }
            #upload-button-input svg { color: #2d6a4f !important; opacity: 1 !important; }

            .min-h-svh > div:first-child {
                background: rgba(255,255,255,0.88) !important;
                border-right: 1px solid rgba(82,183,136,0.20) !important;
            }
            .min-h-svh > div:last-child:not(:first-child) {
                background: linear-gradient(160deg, #2d6a4f 0%, #1e5048 50%, #163047 100%) !important;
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
            body, #root {
                background: transparent !important;
                min-height: 100vh;
            }
            ${darkCSS}

            a[href*="chainlit.io"], a[href*="chainlit"] { display: none !important; }
        `;
    }

    // ---- Login page customization ----
    let _loginSetupDone = false;
    function setupLoginUI() {
        if (_loginSetupDone) return;

        const logoArea = document.querySelector("div.flex.justify-center.gap-2, div.flex.justify-center.gap-2.md\\:justify-start");
        if (logoArea && !logoArea.dataset.medCustom) {
            logoArea.dataset.medCustom = "1";
            logoArea.innerHTML =
                '<div style="display:flex;align-items:center;gap:10px">' +
                  '<span style="font-size:36px;line-height:1">🏥</span>' +
                  '<div>' +
                    '<div style="font-weight:700;font-size:20px;color:#2d6a4f;line-height:1.2">医疗科普助手</div>' +
                    '<div style="font-size:11px;color:#52514e;margin-top:2px">Medical Knowledge Q&amp;A System</div>' +
                  '</div>' +
                '</div>';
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
                '还没有账号？<a href="http://localhost:8000/register" ' +
                'style="color:#2d6a4f;font-weight:600;text-decoration:underline;margin-left:4px">' +
                '立即注册</a>';
            submitBtn.parentNode.insertBefore(row, submitBtn.nextSibling);
            _loginSetupDone = true;
        }
    }

    // Watch <html> class changes — re-apply CSS whenever Chainlit switches theme
    let _lastTheme = null;
    const _themeObserver = new MutationObserver(() => {
        const current = getCurrentTheme();
        if (current !== _lastTheme) {
            _lastTheme = current;
            applyTheme(current);
        }
    });

    // Watch DOM for login page elements
    const _domObserver = new MutationObserver(() => { setupLoginUI(); });

    function init() {
        if (document.body && document.head) {
            _lastTheme = getCurrentTheme();
            applyTheme(_lastTheme);
            setupLoginUI();
            _themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
            _domObserver.observe(document.body, { childList: true, subtree: true });
        } else {
            setTimeout(init, 80);
        }
    }

    document.readyState === "loading"
        ? document.addEventListener("DOMContentLoaded", init)
        : init();
})();
