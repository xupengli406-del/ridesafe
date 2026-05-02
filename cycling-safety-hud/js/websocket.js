class AlertWebSocket {
    constructor(boardIP, port = 8765) {
        this.url = `ws://${boardIP}:${port}`;
        this.ws = null;
        this.onAlert = null;
        this.onStatusChange = null;
        this.reconnectInterval = 2000;
        this.shouldReconnect = true;
        this.reconnectTimer = null;
    }

    connect() {
        this.shouldReconnect = true;
        this._doConnect();
    }

    _doConnect() {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) return;

        this._setStatus('connecting');
        this.ws = new WebSocket(this.url);

        this.ws.onopen = () => {
            this._setStatus('connected');
        };

        this.ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.type === 'alert' && this.onAlert) {
                    this.onAlert(data);
                }
            } catch (e) {
                console.error('JSON 解析错误:', e);
            }
        };

        this.ws.onclose = () => {
            this._setStatus('disconnected');
            if (this.shouldReconnect) {
                this.reconnectTimer = setTimeout(() => this._doConnect(), this.reconnectInterval);
            }
        };

        this.ws.onerror = () => {
            this.ws.close();
        };
    }

    disconnect() {
        this.shouldReconnect = false;
        clearTimeout(this.reconnectTimer);
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }
        this._setStatus('disconnected');
    }

    _setStatus(status) {
        if (this.onStatusChange) this.onStatusChange(status);
    }
}
