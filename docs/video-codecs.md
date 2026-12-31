# Compatibilidade de vídeo — DevLite Player 1.0.0

## Resultado da homologação

O GStreamer é o motor principal e decodifica H.264, H.265, VP8 e VP9 no ambiente homologado. O arquivo AV1 testado falha antes do primeiro frame com `Missing decoder: AV1 (video/x-av1)`.

O FFmpeg instalado possui `libdav1d`, `libaom-av1` e decodifica o arquivo AV1 para `null`. Porém, usá-lo dentro da janela exigiria uma ponte de processo/pipe para transportar frames raw ao GTK e outro caminho para sincronizar áudio, vídeo, seek, pausa, volume e encerramento. Essa solução acrescentaria cópias de memória, consumo de CPU/RAM, tratamento de timestamps e risco de processos residuais; portanto não foi implementada como fallback.

## Detecção

Antes de iniciar um arquivo local, [video_codecs.py](../devlite_player/video_codecs.py) consulta o codec de vídeo com FFprobe e verifica o decoder registrado no GStreamer. Se estiver ausente, o player não inicia uma reprodução que resultaria em tela preta e informa que o decoder GStreamer necessário está indisponível. Erros de plugin ou negociação durante a reprodução também são convertidos para a mesma mensagem amigável.

## Dependência recomendada

O pacote Debian declara `gstreamer1.0-libav`, que é a menor dependência oficial coerente com o motor existente. Não foi instalado automaticamente. O sistema atual possui `libgstlibav.so`, mas não registra `avdec_av1`; uma atualização oficial desse plugin só deve ser feita na distribuição quando autorizada e validada.

## Testes isolados

Foram gerados arquivos temporários sem modificar mídias do usuário:

- `videotestsrc`: 20 frames recebidos via `appsink`.
- MP3: 43 buffers de áudio e EOS normal.
- H.264: 5 frames e caps `video/x-raw` negociadas.
- H.265: 5 frames e caps `video/x-raw` negociadas.
- VP8: 5 frames e caps `video/x-raw` negociadas.
- VP9: 5 frames e caps `video/x-raw` negociadas.
- AV1: zero frames e erro de decoder ausente no GStreamer.
- H.264 com áudio: EOS normal, 5 frames de vídeo e 47 buffers de áudio com timestamps sobrepostos.

Os testes automatizados existentes permanecem aprovados.
