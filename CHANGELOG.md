# Changelog

## 1.0.0 — 2026-12-31

- Reprodução local de áudio e vídeo com GStreamer.
- Renderização de vídeo H.264 integrada ao GTK.
- Biblioteca SQLite, busca, favoritos, histórico e playlists M3U/M3U8.
- Fila, aleatório, repetição, equalizador, legendas externas e controle de velocidade.
- Streaming externo oficial para Spotify, Deezer e YouTube Music.
- Rádios HTTP/HTTPS com validação e suporte M3U/PLS.
- Monitoramento somente leitura das pastas do DevLite Downloader.
- Detecção de codec via FFprobe e mensagens amigáveis para decodificadores ausentes.
- Dependência `gstreamer1.0-libav` declarada para codecs suportados pelo plugin instalado.

### Limitações conhecidas

- AV1 não é reproduzido quando não há decoder AV1 registrado no GStreamer.
- O FFmpeg não é usado como fallback: uma ponte de frames exigiria mais memória, CPU e complexidade de sincronização.
- Rádios online e reprodução AV1 permanecem pendentes de homologação completa.
