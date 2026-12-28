# docker build -t freeswitch-lab .
# docker run -d --name fs --network host -v ./conf:/etc/freeswitch freeswitch-lab
FROM ubuntu:24.04
ENV SOUNDS=1
COPY build-from-source.sh /tmp/
RUN bash /tmp/build-from-source.sh && rm -r /usr/src/fs
HEALTHCHECK --interval=30s CMD fs_cli -x status | grep -q ready
CMD ["freeswitch", "-u", "freeswitch", "-g", "freeswitch", "-nonat", "-nf", "-nc"]
