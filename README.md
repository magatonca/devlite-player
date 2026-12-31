# DevLite Player 1.0.0

Reprodutor multimídia local para Linux, com GTK 3, GStreamer, FFprobe e SQLite.

## Desenvolvimento

```sh
/usr/bin/python3 -m devlite_player
pytest -q
```

O uso de `/usr/bin/python3` no Linux DevLite garante acesso ao PyGObject instalado pelo sistema. O núcleo também funciona em Python sem GTK para indexação e testes.

## Instalação local

```sh
./install-local.sh
```

O aplicativo usa apenas referências aos arquivos originais e guarda dados nos diretórios XDG. A remoção da biblioteca não remove mídia física.

## Estado da versão 1.0.0

Homologado manualmente: MP3, áudio de vídeos, vídeo H.264 integrado ao GTK, barra de progresso, tempo/duração e acesso externo aos serviços de streaming. O motor principal é o GStreamer; não há fallback FFmpeg.

### Limitações registradas

AV1 depende de um decoder disponível no GStreamer. Quando o decoder não é encontrado, o Player detecta o codec via FFprobe, não inicia uma reprodução que resultaria em tela preta e exibe uma mensagem amigável. O FFmpeg instalado possui suporte AV1, mas não é usado como fallback para evitar uma ponte complexa de frames e áudio.

Rádios online e reprodução AV1 não estão homologadas nesta versão.

## Streaming e Rádios Online

Spotify, Deezer e YouTube Music aparecem como atalhos para o aplicativo oficial, quando instalado, ou para o navegador padrão. Não há login, armazenamento de senha, API privada, cookies, DRM bypass ou download de conteúdo protegido.

Rádios HTTP/HTTPS podem ser cadastradas na seção **Streaming e Rádios** e reproduzidas pelo GStreamer. Playlists M3U/M3U8/PLS aceitam somente endereços HTTP(S); HLS depende dos plugins GStreamer disponíveis.

## Dependências do sistema

Python 3, GTK 3/PyGObject, GStreamer 1.x com plugins de reprodução, `gstreamer1.0-libav`, FFprobe e SQLite. Os codecs efetivos dependem dos plugins instalados no sistema.

## Release e integração futura

O pacote final é `devlite-player_1.0.0_amd64.deb`. O checksum é gerado em `SHA256SUMS`. A assinatura destacada deve ser criada pelo responsável como `SHA256SUMS.sig`, usando a chave oficial **DevLite OS Release** e o script `packaging/sign-release.sh`; a chave não está armazenada neste repositório.

O arquivo `packaging/devlite-updater.json.in` define os campos mínimos para futura integração com o DevLite Updater, sem ativar publicação ou atualização automática.
