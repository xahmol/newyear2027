# Happy new year 2027, a greeting card for the Ultimate 64. See README.md.
-include .env
CC = $(HOME)/oscar64/bin/oscar64
LIB = lib/ultimate-uci-oscar64/include
FLAGS = -i=$(LIB) -tm=c64 -tf=prg -O2 -dNOFLOAT -dDATA_QUEUE_SZ=64 -dSTATUS_QUEUE_SZ=32 \
        -dUII_COMMAND_MAX=64 -dUII_UPIC_RELOC_COLS=31 -dUII_UPIC_RELOC_BASE=0xE000 \
        -dUII_UPIC_INIT=first -dUII_TURBO_CODE=first -dUII_TURBO_DATA=firstdata \
        -dUII_COMMON_CODE=first -dUII_COMMON_DATA=firstdata -dUII_COMMON_BSS=firstbss \
        -dUII_DOS_CODE=first -dUII_DOS_DATA=firstdata -dUII_DOS_BSS=firstbss
SRC = src/main.c src/assets.h $(wildcard $(LIB)/*.[ch])
DIR = /SD/idi8b/newyear2027
FILES = build/newyear2027.prg build/newyear.pcm newyear2027.cfg

.PHONY: all assets look run deploy check-deploy zip clean
all: build/newyear2027.prg build/newyear.pcm

build/newyear2027.prg: $(SRC)
	$(CC) $(FLAGS) -n -o=$@ src/main.c
# test versions: in the emulator; the frame's time; 48 MHz tried on an Elite II
build/test.prg: $(SRC) src/test.h
	$(CC) $(FLAGS) -dTEST -n -o=$@ src/main.c
build/measure.prg: $(SRC)
	$(CC) $(FLAGS) -dMEASURE -n -o=$@ src/main.c
build/force48.prg: $(SRC)
	$(CC) $(FLAGS) -dMEASURE -dFORCE48 -n -o=$@ src/main.c

# picture, letters, music and sounds in one file (needs Python with numpy and Pillow, ffmpeg);
# src/assets.h holds their places in it
src/assets.h: build/newyear.pcm
build/newyear.pcm: tools/mkassets.py tools/picture.py assets/greeting.txt assets/auldlang.flac $(wildcard assets/bang/*.ogg)
	mkdir -p build
	python3 tools/mkassets.py assets/greeting.txt assets/auldlang.flac src/assets.h $@ assets/bang/*.ogg

look: build/test.prg build/newyear.pcm
	mkdir -p build/stick && cp build/newyear.pcm build/stick/
	VICE_UCI=$(VICE_UCI) python3 tools/look.py 230000000 build/look.png

check-deploy:
	@test -n "$(ULTIP1)" || { echo "Set ULTIP1 in .env"; exit 1; }
deploy: all check-deploy
	for f in $(FILES); do curl -s -S --ftp-create-dirs -T $$f "ftp://$(ULTIP1)$(DIR)/" || exit 1; done
run: all check-deploy
	curl -s -S -X POST -H "Content-Type: application/octet-stream" --data-binary @build/newyear2027.prg "http://$(ULTIP1)/v1/runners:run_prg"

zip: all
	rm -f build/newyear2027.zip; zip -j build/newyear2027.zip $(FILES) README.md LICENSE
clean:
	rm -f build/*.prg build/*.map build/*.lbl build/*.int build/*.asm build/newyear.pcm
