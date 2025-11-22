// VAD Detector - Voice Activity Detection
class VADDetector {
    constructor(config = {}) {
        this.threshold = config.silenceThreshold || -30;
        this.hangoverTime = config.hangoverTime || 300;
        this.minRecordingTime = config.minRecordingTime || 800;
        this.restartDelay = config.restartDelay || 500;

        this.audioContext = null;
        this.analyser = null;
        this.isDetecting = false;
        this.lastSpeechTime = null;
        this.recordingStartTime = null;
        this.cooldownActive = false;
        this.silenceTimer = null;
        this.animationFrameId = null;

        // Callbacks
        this.onSpeechStartCallback = null;
        this.onSpeechEndCallback = null;
        this.onLevelUpdateCallback = null;

        // For UI updates with debouncing
        this.lastUIUpdate = 0;
    }

    async start(mediaStream) {
        if (this.isDetecting) {
            console.warn('VAD already running');
            return;
        }

        try {
            // Create audio context and analyser
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 2048;
            this.analyser.smoothingTimeConstant = 0.3;

            // Connect stream to analyser
            const source = this.audioContext.createMediaStreamSource(mediaStream);
            source.connect(this.analyser);

            this.isDetecting = true;
            this.recordingStartTime = Date.now();

            // Start monitoring
            this.checkAudioLevel();

            console.log('VAD started');
        } catch (error) {
            console.error('Error starting VAD:', error);
            this.isDetecting = false;
        }
    }

    stop() {
        this.isDetecting = false;

        if (this.animationFrameId) {
            cancelAnimationFrame(this.animationFrameId);
            this.animationFrameId = null;
        }

        if (this.silenceTimer) {
            clearTimeout(this.silenceTimer);
            this.silenceTimer = null;
        }

        if (this.audioContext) {
            this.audioContext.close();
            this.audioContext = null;
        }

        this.analyser = null;
        console.log('VAD stopped');
    }

    checkAudioLevel() {
        if (!this.analyser || !this.isDetecting) return;

        // Use requestAnimationFrame for better performance
        const check = () => {
            if (!this.isDetecting) return;

            const dataArray = new Uint8Array(this.analyser.frequencyBinCount);
            this.analyser.getByteFrequencyData(dataArray);

            // Calculate average level
            const average = dataArray.reduce((a, b) => a + b) / dataArray.length;
            const dB = 20 * Math.log10(average / 255);

            // Update UI max every 100ms, not every frame
            if (!this.lastUIUpdate || Date.now() - this.lastUIUpdate > 100) {
                if (this.onLevelUpdateCallback) {
                    this.onLevelUpdateCallback(dB);
                }
                this.lastUIUpdate = Date.now();
            }

            // VAD logic
            if (dB > this.threshold) {
                this.onSpeechDetected();
            } else {
                this.onSilenceDetected();
            }

            // Continue monitoring
            this.animationFrameId = requestAnimationFrame(check);
        };

        this.animationFrameId = requestAnimationFrame(check);
    }

    onSpeechDetected() {
        this.lastSpeechTime = Date.now();

        // Clear any pending silence timer
        if (this.silenceTimer) {
            clearTimeout(this.silenceTimer);
            this.silenceTimer = null;
        }

        // Trigger speech start callback (only once)
        if (this.onSpeechStartCallback && !this.lastSpeechTime) {
            this.onSpeechStartCallback();
        }
    }

    onSilenceDetected() {
        // Only process silence if we've detected speech before
        if (!this.lastSpeechTime) return;

        // Don't trigger if already in hangover period
        if (this.silenceTimer) return;

        // Start hangover timer
        this.silenceTimer = setTimeout(() => {
            const recordingDuration = Date.now() - this.recordingStartTime;

            // Only trigger speech end if we've recorded long enough
            if (recordingDuration >= this.minRecordingTime && !this.cooldownActive) {
                if (this.onSpeechEndCallback) {
                    this.onSpeechEndCallback();
                }

                // Enter cooldown
                this.cooldownActive = true;
                setTimeout(() => {
                    this.cooldownActive = false;
                }, this.restartDelay);
            }

            // Reset for next detection
            this.lastSpeechTime = null;
            this.silenceTimer = null;
        }, this.hangoverTime);
    }

    onSpeechStart(callback) {
        this.onSpeechStartCallback = callback;
    }

    onSpeechEnd(callback) {
        this.onSpeechEndCallback = callback;
    }

    onLevelUpdate(callback) {
        this.onLevelUpdateCallback = callback;
    }

    updateThreshold(newThreshold) {
        this.threshold = newThreshold;
        console.log('VAD threshold updated to:', newThreshold, 'dB');
    }
}
