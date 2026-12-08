const { app, BrowserWindow } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let mainWindow;
let pythonProcess;

function startPythonBackend() {
  const pythonScript = path.join(__dirname, '..', 'core', 'server.py');
  pythonProcess = spawn('python', [pythonScript], {
    stdio: 'inherit',
    windowsHide: true
  });

  pythonProcess.on('error', (err) => {
    console.warn('Não foi possível iniciar o Python automaticamente:', err.message);
  });
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1300,
    height: 850,
    minWidth: 1000,
    minHeight: 700,
    backgroundColor: '#0c101a',
    title: 'FM27 Assistant | AI Companion',
    autoHideMenuBar: true,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true
    }
  });

  // Em modo dev, carrega do servidor Vite
  const devUrl = 'http://localhost:5173';
  mainWindow.loadURL(devUrl).catch(() => {
    console.log('Aguardando servidor de desenvolvimento...');
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

app.whenReady().then(() => {
  startPythonBackend();
  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (pythonProcess) {
    try {
      pythonProcess.kill();
    } catch (e) {}
  }
  if (process.platform !== 'darwin') {
    app.quit();
  }
});
