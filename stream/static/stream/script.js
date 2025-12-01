// Servicio para la API de api.video
class ApiVideoService {
    constructor(apiKey, baseUrl) {
        this.apiKey = apiKey;
        this.baseUrl = baseUrl;
        this.accessToken = null;
    }

    async authenticate() {
        try {
            const response = await fetch(`${this.baseUrl}/auth/api-key`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    apiKey: this.apiKey
                })
            });

            if (!response.ok) {
                throw new Error('Error en autenticación');
            }

            const data = await response.json();
            this.accessToken = data.access_token;
            return data.access_token;
        } catch (error) {
            console.error('Error autenticando con api.video:', error);
            throw error;
        }
    }

    async createLiveStream(streamData) {
        await this.authenticate();

        const response = await fetch(`${this.baseUrl}/live-streams`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${this.accessToken}`
            },
            body: JSON.stringify(streamData)
        });

        if (!response.ok) {
            throw new Error('Error creando live stream');
        }

        return await response.json();
    }

    async getLiveStream(streamId) {
        await this.authenticate();

        const response = await fetch(`${this.baseUrl}/live-streams/${streamId}`, {
            method: 'GET',
            headers: {
                'Authorization': `Bearer ${this.accessToken}`
            }
        });

        if (!response.ok) {
            throw new Error('Error obteniendo stream');
        }

        return await response.json();
    }

    async deleteLiveStream(streamId) {
        await this.authenticate();

        const response = await fetch(`${this.baseUrl}/live-streams/${streamId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${this.accessToken}`
            }
        });

        if (!response.ok) {
            throw new Error('Error eliminando stream');
        }

        return true;
    }
}

// Clase principal del stream
class StreamManager {
    constructor() {
        this.apiVideoService = new ApiVideoService(
            API_VIDEO_CONFIG.apiKey,
            API_VIDEO_CONFIG.baseUrl
        );
        this.currentStream = null;
        this.isStreaming = false;
        this.player = null;
        this.init();
    }

    init() {
        this.bindEvents();
        this.initializeChat();
        
        // Si ya hay un stream en vivo, cargarlo
        if (STREAM_CONFIG.isLive && STREAM_CONFIG.liveStreamId) {
            this.loadExistingStream(STREAM_CONFIG.liveStreamId);
        }
    }

    bindEvents() {
        document.getElementById('startStream').addEventListener('click', () => this.startStream());
        document.getElementById('stopStream').addEventListener('click', () => this.stopStream());
        document.getElementById('sendMessage').addEventListener('click', () => this.sendMessage());
        document.getElementById('messageInput').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendMessage();
            }
        });
    }

    async startStream() {
        try {
            const startBtn = document.getElementById('startStream');
            const stopBtn = document.getElementById('stopStream');
            const status = document.getElementById('streamStatus');
            
            startBtn.disabled = true;
            status.textContent = 'Estado: Creando stream...';

            // Crear nuevo live stream
            const streamData = {
                name: `Stream de ${STREAM_CONFIG.streamerName} - ${new Date().toLocaleString()}`,
                record: true,
                public: true
            };

            this.currentStream = await this.apiVideoService.createLiveStream(streamData);
            
            // Actualizar UI
            status.textContent = 'Estado: Transmitiendo - EN VIVO';
            status.classList.add('live');
            stopBtn.disabled = false;
            this.isStreaming = true;

            // Actualizar título del stream
            document.getElementById('streamTitle').textContent = '¡En vivo ahora!';
            
            // Mostrar información del stream para el streamer
            this.showStreamInfo(this.currentStream);

            console.log('Stream creado:', this.currentStream);
            
        } catch (error) {
            console.error('Error iniciando stream:', error);
            this.updateStreamStatus('Error iniciando stream', false);
            document.getElementById('startStream').disabled = false;
        }
    }

    async stopStream() {
        try {
            if (!this.currentStream) return;

            const startBtn = document.getElementById('startStream');
            const stopBtn = document.getElementById('stopStream');
            const status = document.getElementById('streamStatus');
            
            stopBtn.disabled = true;
            status.textContent = 'Estado: Deteniendo stream...';

            // Eliminar el stream
            await this.apiVideoService.deleteLiveStream(this.currentStream.liveStreamId);
            
            // Actualizar UI
            status.textContent = 'Estado: No transmitiendo';
            status.classList.remove('live');
            startBtn.disabled = false;
            this.isStreaming = false;
            this.currentStream = null;

            // Limpiar reproductor
            document.getElementById('player-container').innerHTML = 
                '<p>Stream finalizado. Inicia un nuevo stream cuando quieras.</p>';
            
            document.getElementById('streamTitle').textContent = 'Stream offline';

            console.log('Stream detenido');
            
        } catch (error) {
            console.error('Error deteniendo stream:', error);
            this.updateStreamStatus('Error deteniendo stream', false);
        }
    }

    async loadExistingStream(streamId) {
        try {
            this.currentStream = await this.apiVideoService.getLiveStream(streamId);
            
            // Actualizar UI para stream en vivo
            this.updateStreamStatus('Transmitiendo - EN VIVO', true);
            document.getElementById('startStream').disabled = true;
            document.getElementById('stopStream').disabled = false;
            document.getElementById('streamTitle').textContent = '¡En vivo ahora!';
            
            this.showStreamInfo(this.currentStream);
            
        } catch (error) {
            console.error('Error cargando stream existente:', error);
        }
    }

    showStreamInfo(stream) {
        const playerContainer = document.getElementById('player-container');
        
        // Para el streamer: mostrar información de conexión
        if (stream.streamKey) {
            playerContainer.innerHTML = `
                <div style="padding: 20px; text-align: center;">
                    <h3>Información para transmitir</h3>
                    <p><strong>URL del servidor:</strong> rtmp://broadcast.api.video/s</p>
                    <p><strong>Clave de stream:</strong> ${stream.streamKey}</p>
                    <p>Usa esta información en tu software de streaming (OBS, etc.)</p>
                    <div style="margin-top: 20px;">
                        <h4>URL para espectadores:</h4>
                        <a href="${stream.assets.player}" target="_blank" style="color: #9147ff;">
                            ${stream.assets.player}
                        </a>
                    </div>
                </div>
            `;
        }
        
        // Para espectadores: mostrar el reproductor
        else {
            playerContainer.innerHTML = `
                <iframe 
                    src="${stream.assets.player}" 
                    width="100%" 
                    height="100%" 
                    frameborder="0" 
                    allowfullscreen>
                </iframe>
            `;
        }
    }

    updateStreamStatus(message, isLive) {
        const status = document.getElementById('streamStatus');
        status.textContent = `Estado: ${message}`;
        
        if (isLive) {
            status.classList.add('live');
        } else {
            status.classList.remove('live');
        }
    }

    // Funcionalidad del chat (simulada)
    initializeChat() {
        // Datos de ejemplo para el chat
        const sampleUsers = [
            { username: "Carlos Moreno", avatar: "https://i.pravatar.cc/150?img=70" },
            { username: "Mariana Espinoza", avatar: "https://i.pravatar.cc/150?img=20" },
            { username: "Jesús Maya", avatar: "https://i.pravatar.cc/150?img=60" },
            { username: "Alfredo Mancilla", avatar: "https://i.pravatar.cc/150?img=11" },
            { username: "Guadalupe Uriostegui", avatar: "https://i.pravatar.cc/150?img=5" }
        ];

        const sampleMessages = [
            "Buenas tardes!!!",
            "Hola, ¿Qué tal?",
            "¿Alguien más tiene problemas con el servidor?",
            "Nunca había visto algo como eso...",
            "Creo que voy a vómitar",
            "¿Cómo se llama ese procedimiento?",
            "¿Algún libro de medicina que recomienden?",
            "Este no se parece a lo que viene en los libros",
            "Qué increíble es la medicina",
            "Qué nervios"
        ];

        // Agregar algunos mensajes iniciales
        for (let i = 0; i < 5; i++) {
            setTimeout(() => {
                this.addMessageToChat(this.generateRandomMessage(sampleUsers, sampleMessages));
            }, i * 1000);
        }
        
        // Simular mensajes en tiempo real
        setInterval(() => {
            if (Math.random() > 0.3 && this.isStreaming) {
                this.addMessageToChat(this.generateRandomMessage(sampleUsers, sampleMessages));
            }
        }, 3000);
    }

    generateRandomMessage(users, messages) {
        const user = users[Math.floor(Math.random() * users.length)];
        const message = messages[Math.floor(Math.random() * messages.length)];
        
        return {
            username: user.username,
            avatar: user.avatar,
            text: message
        };
    }

    addMessageToChat(messageData) {
        const chatMessages = document.getElementById('chatMessages');
        const messageElement = document.createElement('div');
        messageElement.className = 'message';
        
        messageElement.innerHTML = `
            <img src="${messageData.avatar}" alt="${messageData.username}" class="user-avatar">
            <div class="message-content">
                <span class="username">${messageData.username}:</span>
                <span class="message-text">${messageData.text}</span>
            </div>
        `;
        
        chatMessages.appendChild(messageElement);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    sendMessage() {
        const messageInput = document.getElementById('messageInput');
        const messageText = messageInput.value.trim();
        
        if (messageText) {
            const userMessage = {
                username: "Tú",
                avatar: "https://i.pravatar.cc/150?img=6",
                text: messageText
            };
            
            this.addMessageToChat(userMessage);
            messageInput.value = '';
        }
    }
}

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', () => {
    new StreamManager();
});