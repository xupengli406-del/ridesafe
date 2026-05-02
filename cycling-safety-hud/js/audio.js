class AlertAudio {
    constructor() {
        this.ctx = null;
    }

    init() {
        this.ctx = new (window.AudioContext || window.webkitAudioContext)();
        if (this.ctx.state === 'suspended') {
            this.ctx.resume();
        }
    }

    playBeep(frequency, duration, repeat = 1) {
        if (!this.ctx) return;
        for (let i = 0; i < repeat; i++) {
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            osc.connect(gain);
            gain.connect(this.ctx.destination);

            osc.frequency.value = frequency;
            osc.type = 'square';

            const startTime = this.ctx.currentTime + i * (duration + 0.08);
            gain.gain.setValueAtTime(0.4, startTime);
            gain.gain.exponentialRampToValueAtTime(0.01, startTime + duration);

            osc.start(startTime);
            osc.stop(startTime + duration);
        }
    }

    playAlert(severity) {
        switch (severity) {
            case 'low':
                break;
            case 'medium':
                this.playBeep(800, 0.15, 1);
                break;
            case 'high':
                this.playBeep(1000, 0.12, 2);
                break;
            case 'critical':
                this.playBeep(1200, 0.08, 4);
                break;
        }
    }

    speak(text) {
        if (!('speechSynthesis' in window)) return;
        speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = 'zh-CN';
        utterance.rate = 1.4;
        utterance.volume = 1.0;
        speechSynthesis.speak(utterance);
    }
}
