const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const PROJECT_ROOT = path.resolve(__dirname, '..');
const HTML_FILE = path.join(PROJECT_ROOT, 'presentation', 'index.html');
const PDF_OUTPUT = path.join(PROJECT_ROOT, 'presentation', 'presentation.pdf');
const PORT = 9222;

let BROWSER_PATH = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
if (!fs.existsSync(BROWSER_PATH)) {
    BROWSER_PATH = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
}

console.log('Using Browser:', BROWSER_PATH);

async function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function fetchJson(url) {
    return new Promise((resolve, reject) => {
        http.get(url, (res) => {
            let data = '';
            res.on('data', chunk => data += chunk);
            res.on('end', () => {
                try {
                    resolve(JSON.parse(data));
                } catch (e) {
                    reject(e);
                }
            });
        }).on('error', reject);
    });
}

async function main() {
    const fileUrl = 'file:///' + HTML_FILE.replace(/\\/g, '/') + '?print-pdf';
    console.log('Target URL:', fileUrl);

    // Khởi động browser với trang trắng ban đầu
    const browser = spawn(BROWSER_PATH, [
        '--headless',
        `--remote-debugging-port=${PORT}`,
        '--disable-gpu',
        '--no-first-run',
        '--no-default-browser-check',
        '--allow-file-access-from-files',
        'about:blank'
    ]);

    browser.on('error', (err) => {
        console.error('Failed to start browser:', err);
        process.exit(1);
    });

    // Chờ browser khởi động
    let target = null;
    for (let i = 0; i < 20; i++) {
        await sleep(500);
        try {
            const targets = await fetchJson(`http://127.0.0.1:${PORT}/json/list`);
            if (targets && targets.length > 0) {
                target = targets.find(t => t.type === 'page') || targets[0];
                if (target && target.webSocketDebuggerUrl) {
                    break;
                }
            }
        } catch (e) {
            // Đợi browser sẵn sàng
        }
    }

    if (!target || !target.webSocketDebuggerUrl) {
        console.error('Could not connect to browser target');
        browser.kill();
        process.exit(1);
    }

    console.log('Connected to target.');
    const ws = new WebSocket(target.webSocketDebuggerUrl);

    let id = 1;
    const pending = new Map();

    function send(method, params = {}) {
        return new Promise((resolve, reject) => {
            const msgId = id++;
            pending.set(msgId, { resolve, reject });
            ws.send(JSON.stringify({ id: msgId, method, params }));
        });
    }

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.id && pending.has(msg.id)) {
            const { resolve, reject } = pending.get(msg.id);
            pending.delete(msg.id);
            if (msg.error) reject(msg.error);
            else resolve(msg.result);
        }
    };

    await new Promise((resolve, reject) => {
        ws.onopen = resolve;
        ws.onerror = reject;
    });

    console.log('WebSocket connected. Setting up page hooks...');
    await send('Page.enable');
    await send('Runtime.enable');

    // Chặn window.print() tự động ngay từ trước khi nạp trang
    await send('Page.addScriptToEvaluateOnNewDocument', {
        source: 'window.print = function() { console.log("Native window.print() intercepted for CDP export."); };'
    });

    // Điều hướng tới URL presentation
    console.log('Navigating to presentation with ?print-pdf...');
    await send('Page.navigate', { url: fileUrl });

    // Chờ Reveal.js nạp và phân trang
    console.log('Waiting for Reveal.js to render all print-pdf pages...');
    await sleep(4000);

    const evalRes = await send('Runtime.evaluate', {
        expression: "document.querySelectorAll('.pdf-page, section').length"
    });
    console.log('DOM elements detected:', evalRes.result?.value);

    // Xuất file PDF chất lượng cao chuẩn 16:9 1920x1080
    console.log('Printing to PDF (1920x1080 16:9)...');
    const pdfRes = await send('Page.printToPDF', {
        landscape: true,
        printBackground: true,
        preferCSSPageSize: true,
        paperWidth: 20, // 1920 / 96 = 20 inches
        paperHeight: 11.25, // 1080 / 96 = 11.25 inches
        marginTop: 0,
        marginBottom: 0,
        marginLeft: 0,
        marginRight: 0
    });

    if (pdfRes && pdfRes.data) {
        const buffer = Buffer.from(pdfRes.data, 'base64');
        fs.writeFileSync(PDF_OUTPUT, buffer);
        console.log(`\n🎉 THÀNH CÔNG! File PDF đã được xuất tại: ${PDF_OUTPUT}`);
        console.log(`Dung lượng file: ${(buffer.length / 1024).toFixed(1)} KB`);
    } else {
        console.error('Failed to get PDF data');
    }

    ws.close();
    browser.kill();
    process.exit(0);
}

main().catch(err => {
    console.error('Error:', err);
    process.exit(1);
});
