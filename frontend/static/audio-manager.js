// Audio Manager - Handles audio queue and playback
class AudioManager {
    constructor() {
        this.audioQueue = [];
        this.audioPlayer = document.getElementById('audio-player');
        this.isPlaying = false;
        this.onPlayCallback = null;
        this.onEndedCallback = null;

        this.setupEventListeners();
    }

    setupEventListeners() {
        this.audioPlayer.addEventListener('play', () => {
            this.isPlaying = true;
            if (this.onPlayCallback) {
                this.onPlayCallback();
            }
        });

        this.audioPlayer.addEventListener('ended', () => {
            this.isPlaying = false;
            if (this.onEndedCallback) {
                this.onEndedCallback();
            }
            this.playNext();
        });

        this.audioPlayer.addEventListener('error', () => {
            this.isPlaying = false;
            if (this.onEndedCallback) {
                this.onEndedCallback();
            }
            this.playNext();
        });

        this.audioPlayer.addEventListener('pause', () => {
            if (this.audioPlayer.ended) {
                this.isPlaying = false;
                if (this.onEndedCallback) {
                    this.onEndedCallback();
                }
            }
        });
    }

    onPlay(callback) {
        this.onPlayCallback = callback;
    }

    onEnded(callback) {
        this.onEndedCallback = callback;
    }

    enqueue(audioData, format = 'audio/wav') {
        this.audioQueue.push({ data: audioData, format });

        if (!this.isPlaying && !this.audioPlayer.paused) {
            // Audio player thinks it's playing but we're not
            this.isPlaying = false;
        }

        if (!this.isPlaying) {
            this.playNext();
        }
    }

    playNext() {
        if (this.audioQueue.length === 0) {
            return;
        }

        const { data, format } = this.audioQueue.shift();

        try {
            const audioBlob = this.base64ToBlob(data, format);
            const audioUrl = URL.createObjectURL(audioBlob);

            this.audioPlayer.src = audioUrl;
            this.audioPlayer.play().catch(err => {
                console.error('Audio playback error:', err);
                this.isPlaying = false;
                this.playNext(); // Try next in queue
            });
        } catch (error) {
            console.error('Error creating audio blob:', error);
            this.isPlaying = false;
            this.playNext();
        }
    }

    base64ToBlob(base64, mimeType) {
        const byteCharacters = atob(base64);
        const byteNumbers = new Array(byteCharacters.length);

        for (let i = 0; i < byteCharacters.length; i++) {
            byteNumbers[i] = byteCharacters.charCodeAt(i);
        }

        const byteArray = new Uint8Array(byteNumbers);
        return new Blob([byteArray], { type: mimeType });
    }

    clear() {
        this.audioQueue = [];
        this.audioPlayer.pause();
        this.audioPlayer.src = '';
        this.isPlaying = false;
    }

    get queueLength() {
        return this.audioQueue.length;
    }
}
