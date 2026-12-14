FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates curl xz-utils libgl1 libx11-6 libxi6 libxrender1 libxfixes3 \
    libxkbcommon0 libsm6 libxxf86vm1 libxext6 libxrandr2 libegl1 libgomp1 libdbus-1-3 ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL --retry 3 https://download.blender.org/release/Blender4.5/blender-4.5.6-linux-x64.tar.xz -o /tmp/b.tar.xz \
    && echo 'd4a6ba867b35d65cfa16929178bcafaa5d774afef93beda5493cacdcd912b3a6  /tmp/b.tar.xz' | sha256sum -c - \
    && mkdir /opt/blender && tar xf /tmp/b.tar.xz -C /opt/blender --strip-components=1 && rm /tmp/b.tar.xz \
    && /opt/blender/blender -b --version
ENV NVIDIA_DRIVER_CAPABILITIES=compute,utility,graphics
ENTRYPOINT ["/opt/blender/blender","-b","--factory-startup","--python-exit-code","1"]
