// 政策智能分析系统 - 自定义JavaScript

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    initializeEnhancements();
});

// 初始化页面增强功能
function initializeEnhancements() {
    addSmoothScrolling();
    addButtonRippleEffect();
    addProgressAnimations();
    addTooltipEnhancements();
    addKeyboardShortcuts();
    addAutoSave();
    addThemeToggle();
}

// 平滑滚动效果
function addSmoothScrolling() {
    // 为所有内部链接添加平滑滚动
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

// 按钮波纹效果
function addButtonRippleEffect() {
    document.addEventListener('click', function(e) {
        if (e.target.tagName === 'BUTTON' || e.target.closest('button')) {
            const button = e.target.tagName === 'BUTTON' ? e.target : e.target.closest('button');
            
            // 创建波纹元素
            const ripple = document.createElement('span');
            const rect = button.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;
            
            ripple.style.cssText = `
                position: absolute;
                width: ${size}px;
                height: ${size}px;
                left: ${x}px;
                top: ${y}px;
                background: rgba(255, 255, 255, 0.6);
                border-radius: 50%;
                transform: scale(0);
                animation: ripple 0.6s linear;
                pointer-events: none;
            `;
            
            // 添加波纹动画样式
            if (!document.querySelector('#ripple-style')) {
                const style = document.createElement('style');
                style.id = 'ripple-style';
                style.textContent = `
                    @keyframes ripple {
                        to {
                            transform: scale(4);
                            opacity: 0;
                        }
                    }
                `;
                document.head.appendChild(style);
            }
            
            button.style.position = 'relative';
            button.style.overflow = 'hidden';
            button.appendChild(ripple);
            
            // 移除波纹元素
            setTimeout(() => {
                ripple.remove();
            }, 600);
        }
    });
}

// 进度动画增强
function addProgressAnimations() {
    // 监听进度条变化
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.type === 'attributes' && mutation.attributeName === 'style') {
                const progressBar = mutation.target;
                if (progressBar.classList.contains('stProgress')) {
                    animateProgressBar(progressBar);
                }
            }
        });
    });
    
    // 观察所有进度条
    document.querySelectorAll('.stProgress').forEach(progressBar => {
        observer.observe(progressBar, { attributes: true, subtree: true });
    });
}

// 进度条动画
function animateProgressBar(progressBar) {
    const bar = progressBar.querySelector('div > div > div');
    if (bar) {
        bar.style.transition = 'width 0.5s ease-in-out';
        
        // 添加脉冲效果
        bar.style.boxShadow = '0 0 10px rgba(102, 126, 234, 0.5)';
        
        setTimeout(() => {
            bar.style.boxShadow = 'none';
        }, 500);
    }
}

// 工具提示增强
function addTooltipEnhancements() {
    // 为所有带有title属性的元素添加自定义工具提示
    document.querySelectorAll('[title]').forEach(element => {
        const title = element.getAttribute('title');
        element.removeAttribute('title');
        
        const tooltip = document.createElement('div');
        tooltip.className = 'custom-tooltip';
        tooltip.textContent = title;
        tooltip.style.cssText = `
            position: absolute;
            background: #333;
            color: white;
            padding: 8px 12px;
            border-radius: 6px;
            font-size: 12px;
            white-space: nowrap;
            z-index: 1000;
            opacity: 0;
            pointer-events: none;
            transition: opacity 0.3s;
            transform: translateX(-50%);
        `;
        
        element.addEventListener('mouseenter', function(e) {
            document.body.appendChild(tooltip);
            const rect = element.getBoundingClientRect();
            tooltip.style.left = rect.left + rect.width / 2 + 'px';
            tooltip.style.top = rect.top - tooltip.offsetHeight - 8 + 'px';
            tooltip.style.opacity = '1';
        });
        
        element.addEventListener('mouseleave', function() {
            tooltip.style.opacity = '0';
            setTimeout(() => {
                if (tooltip.parentNode) {
                    tooltip.parentNode.removeChild(tooltip);
                }
            }, 300);
        });
    });
}

// 键盘快捷键
function addKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Ctrl+Enter 或 Cmd+Enter 开始分析
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            const analyzeButton = document.querySelector('button[kind="primary"]');
            if (analyzeButton && !analyzeButton.disabled) {
                analyzeButton.click();
                e.preventDefault();
            }
        }
        
        // Ctrl+S 或 Cmd+S 保存报告
        if ((e.ctrlKey || e.metaKey) && e.key === 's') {
            const saveButton = document.querySelector('button:contains("保存")');
            if (saveButton) {
                saveButton.click();
                e.preventDefault();
            }
        }
        
        // Esc 清空结果
        if (e.key === 'Escape') {
            const clearButton = document.querySelector('button:contains("清空")');
            if (clearButton) {
                clearButton.click();
            }
        }
    });
}

// 自动保存功能
function addAutoSave() {
    let autoSaveTimer;
    const textArea = document.querySelector('textarea');
    
    if (textArea) {
        textArea.addEventListener('input', function() {
            clearTimeout(autoSaveTimer);
            
            // 显示保存状态
            showSaveStatus('正在输入...');
            
            autoSaveTimer = setTimeout(() => {
                // 保存到本地存储
                localStorage.setItem('policy_draft', textArea.value);
                showSaveStatus('已自动保存', 'success');
                
                setTimeout(() => {
                    hideSaveStatus();
                }, 2000);
            }, 2000);
        });
        
        // 页面加载时恢复草稿
        const savedDraft = localStorage.getItem('policy_draft');
        if (savedDraft && !textArea.value) {
            textArea.value = savedDraft;
            showSaveStatus('已恢复草稿', 'info');
            setTimeout(() => {
                hideSaveStatus();
            }, 3000);
        }
    }
}

// 显示保存状态
function showSaveStatus(message, type = 'info') {
    let statusElement = document.querySelector('#save-status');
    
    if (!statusElement) {
        statusElement = document.createElement('div');
        statusElement.id = 'save-status';
        statusElement.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 10px 15px;
            border-radius: 6px;
            color: white;
            font-size: 14px;
            z-index: 1000;
            transition: all 0.3s ease;
            transform: translateX(100%);
        `;
        document.body.appendChild(statusElement);
    }
    
    // 设置颜色
    const colors = {
        info: '#17a2b8',
        success: '#28a745',
        warning: '#ffc107',
        error: '#dc3545'
    };
    
    statusElement.style.backgroundColor = colors[type] || colors.info;
    statusElement.textContent = message;
    statusElement.style.transform = 'translateX(0)';
}

// 隐藏保存状态
function hideSaveStatus() {
    const statusElement = document.querySelector('#save-status');
    if (statusElement) {
        statusElement.style.transform = 'translateX(100%)';
    }
}

// 主题切换功能
function addThemeToggle() {
    // 创建主题切换按钮
    const themeToggle = document.createElement('button');
    themeToggle.innerHTML = '🌙';
    themeToggle.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        width: 50px;
        height: 50px;
        border-radius: 50%;
        border: none;
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white;
        font-size: 20px;
        cursor: pointer;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        transition: all 0.3s ease;
        z-index: 1000;
    `;
    
    themeToggle.addEventListener('click', function() {
        toggleTheme();
    });
    
    themeToggle.addEventListener('mouseenter', function() {
        this.style.transform = 'scale(1.1)';
    });
    
    themeToggle.addEventListener('mouseleave', function() {
        this.style.transform = 'scale(1)';
    });
    
    document.body.appendChild(themeToggle);
    
    // 检查保存的主题偏好
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
        enableDarkTheme();
        themeToggle.innerHTML = '☀️';
    }
}

// 切换主题
function toggleTheme() {
    const isDark = document.body.classList.contains('dark-theme');
    const themeToggle = document.querySelector('button[style*="position: fixed"]');
    
    if (isDark) {
        disableDarkTheme();
        themeToggle.innerHTML = '🌙';
        localStorage.setItem('theme', 'light');
    } else {
        enableDarkTheme();
        themeToggle.innerHTML = '☀️';
        localStorage.setItem('theme', 'dark');
    }
}

// 启用暗色主题
function enableDarkTheme() {
    document.body.classList.add('dark-theme');
    
    // 添加暗色主题样式
    if (!document.querySelector('#dark-theme-style')) {
        const darkStyle = document.createElement('style');
        darkStyle.id = 'dark-theme-style';
        darkStyle.textContent = `
            .dark-theme {
                background-color: #1a1a1a !important;
                color: #e0e0e0 !important;
            }
            .dark-theme .main-header {
                background: linear-gradient(135deg, #2d3748, #4a5568) !important;
            }
            .dark-theme .analysis-card {
                background: #2d3748 !important;
                color: #e0e0e0 !important;
                border-left-color: #667eea !important;
            }
            .dark-theme .stTextArea textarea {
                background-color: #2d3748 !important;
                color: #e0e0e0 !important;
                border-color: #4a5568 !important;
            }
            .dark-theme .progress-container {
                background: #2d3748 !important;
                color: #e0e0e0 !important;
            }
        `;
        document.head.appendChild(darkStyle);
    }
}

// 禁用暗色主题
function disableDarkTheme() {
    document.body.classList.remove('dark-theme');
}

// 添加页面加载动画
function addPageLoadAnimation() {
    // 创建加载遮罩
    const loadingOverlay = document.createElement('div');
    loadingOverlay.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: linear-gradient(135deg, #667eea, #764ba2);
        display: flex;
        justify-content: center;
        align-items: center;
        z-index: 9999;
        transition: opacity 0.5s ease;
    `;
    
    loadingOverlay.innerHTML = `
        <div style="text-align: center; color: white;">
            <div style="width: 50px; height: 50px; border: 3px solid rgba(255,255,255,0.3); border-top: 3px solid white; border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto 20px;"></div>
            <h2>政策智能分析系统</h2>
            <p>正在加载...</p>
        </div>
    `;
    
    // 添加旋转动画
    const spinStyle = document.createElement('style');
    spinStyle.textContent = `
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
    `;
    document.head.appendChild(spinStyle);
    
    document.body.appendChild(loadingOverlay);
    
    // 页面加载完成后移除遮罩
    window.addEventListener('load', function() {
        setTimeout(() => {
            loadingOverlay.style.opacity = '0';
            setTimeout(() => {
                loadingOverlay.remove();
            }, 500);
        }, 1000);
    });
}

// 添加滚动到顶部按钮
function addScrollToTopButton() {
    const scrollButton = document.createElement('button');
    scrollButton.innerHTML = '↑';
    scrollButton.style.cssText = `
        position: fixed;
        bottom: 80px;
        right: 20px;
        width: 40px;
        height: 40px;
        border-radius: 50%;
        border: none;
        background: rgba(102, 126, 234, 0.8);
        color: white;
        font-size: 18px;
        cursor: pointer;
        opacity: 0;
        transition: all 0.3s ease;
        z-index: 999;
    `;
    
    scrollButton.addEventListener('click', function() {
        window.scrollTo({
            top: 0,
            behavior: 'smooth'
        });
    });
    
    // 监听滚动事件
    window.addEventListener('scroll', function() {
        if (window.pageYOffset > 300) {
            scrollButton.style.opacity = '1';
        } else {
            scrollButton.style.opacity = '0';
        }
    });
    
    document.body.appendChild(scrollButton);
}

// 初始化所有功能
function initializeAllFeatures() {
    addPageLoadAnimation();
    addScrollToTopButton();
}

// 页面完全加载后执行
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeAllFeatures);
} else {
    initializeAllFeatures();
}

// 导出功能供外部使用
window.PolicyAnalysisEnhancements = {
    showSaveStatus,
    hideSaveStatus,
    toggleTheme,
    enableDarkTheme,
    disableDarkTheme
};