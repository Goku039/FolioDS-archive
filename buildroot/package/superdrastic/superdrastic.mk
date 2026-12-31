################################################################################
#
# superdrastic
#
################################################################################

# Built from source (its build.sh, with Buildroot's GCC instead of clang). It links libdrm and zlib; EGL/GLES (shaders),
# ALSA and libcurl are loaded at run time when present.
SUPERDRASTIC_VERSION = 38ddea84c8326b3ef298afa0307957fb971e5e39
SUPERDRASTIC_SITE = https://github.com/Bananalinux/SuperDrastic.git
SUPERDRASTIC_SITE_METHOD = git
SUPERDRASTIC_LICENSE = MIT
SUPERDRASTIC_LICENSE_FILES = LICENSE THIRD_PARTY.md
SUPERDRASTIC_DEPENDENCIES = libdrm zlib host-python3

SUPERDRASTIC_RC = src/third_party/rcheevos
# Without Buildroot's large-file defines: resume.c interposes both open and open64 (fopen and fopen64), and with
# _FILE_OFFSET_BITS=64 glibc renames open to open64, so the file would define the symbol twice. off_t is 64 bits
# on AArch64 whatever the define.
# And NDEBUG: audio.c includes stb_vorbis under "#pragma GCC visibility push(hidden)", which re-includes assert.h,
# and the toolchain's GCC 14 makes that redeclaration of __assert_fail hidden, so the library can't link it from
# libc. A release build has no use for the asserts anyway (upstream builds with clang, which doesn't do this).
SUPERDRASTIC_CFLAGS = $(filter-out -D_LARGEFILE_SOURCE -D_LARGEFILE64_SOURCE -D_FILE_OFFSET_BITS=64,$(TARGET_CFLAGS)) -DNDEBUG
# Build the virtio variant from separate translation units. The original
# hardware binary and its zero-copy scanout do not include the CPU scaler.
SUPERDRASTIC_VM = $(BR2_EXTERNAL_BANANA_PATH)/package/superdrastic/vm
define SUPERDRASTIC_BUILD_VM
	cd $(@D) && \
		for unit in dsflip menu; do \
			patch --batch --fuzz=0 -o src/$$unit-vm.c src/$$unit.c -i $(SUPERDRASTIC_VM)/$$unit.diff || exit 1; \
			$(TARGET_CC) $(SUPERDRASTIC_CFLAGS) -O2 -fPIC -Wall -Wno-unused-function \
				-DDSFLIP_VERSION='"0.5.0-folio-vm"' -I$(SUPERDRASTIC_VM) -I$(STAGING_DIR)/usr/include/libdrm \
				-Isrc/third_party/stb -c src/$$unit-vm.c -o $$unit-vm.o || exit 1; \
		done && \
		set -- && for f in obj/*.o; do \
			case "$$f" in obj/src_dsflip.c.o|obj/src_menu.c.o) ;; *) set -- "$$@" "$$f" ;; esac; \
		done && \
		$(TARGET_CC) $(SUPERDRASTIC_CFLAGS) -O2 -shared -fPIC -o libsuperdrastic-vm.so \
			dsflip-vm.o menu-vm.o "$$@" $(TARGET_LDFLAGS) -ldrm -lz -lpthread -lm
endef

define SUPERDRASTIC_BUILD_CMDS
	cp $(BR2_EXTERNAL_BANANA_PATH)/package/folio-switch.h $(@D)/src/
	cp $(BR2_EXTERNAL_BANANA_PATH)/../ui/src/bcomp.[ch] $(BR2_EXTERNAL_BANANA_PATH)/../ui/src/bovl.[ch] \
		$(BR2_EXTERNAL_BANANA_PATH)/package/superdrastic/folio_companion.[ch] $(@D)/src/
	cd $(@D) && $(HOST_DIR)/bin/python3 src/rast/kerngen.py src/rast/rast_kern.S
	cd $(@D) && \
		rm -rf obj && mkdir -p obj && \
		DS_VER="$$(cat VERSION)-banana" && \
		SRCS="src/dsflip.c src/folio_companion.c src/bcomp.c src/bovl.c src/shader.c src/audio.c src/ra.c src/ui.c src/volume.c src/cpugov.c src/resume.c src/menu.c src/lang.c src/lid.c \
			$(SUPERDRASTIC_RC)/src/rc_client.c $(SUPERDRASTIC_RC)/src/rc_compat.c $(SUPERDRASTIC_RC)/src/rc_util.c \
			$(SUPERDRASTIC_RC)/src/rc_version.c $(SUPERDRASTIC_RC)/src/rcheevos/*.c $(SUPERDRASTIC_RC)/src/rapi/*.c \
			$(SUPERDRASTIC_RC)/src/rhash/*.c \
			src/rast/rast.c src/rast/b0.c src/rast/fused.c src/rast/fused_neon.c src/rast/fused_asm.c src/rast/defer.c \
			src/rast/hr.c src/rast/comp.c src/rast/rast_kern.S src/rast/spec/*.c" && \
		printf '%s\n' $$SRCS | xargs -P $(PARALLEL_JOBS) -I{} sh -c ' \
			out="obj/$$(printf "%s" "$$1" | tr / _).o"; \
			exec $(TARGET_CC) $(SUPERDRASTIC_CFLAGS) -O2 -fPIC -Wall -Wno-unused-function \
				-DDSFLIP_VERSION="\"'"$$DS_VER"'\"" -DRC_DISABLE_LUA -DRC_CLIENT_SUPPORTS_HASH \
				-I$(STAGING_DIR)/usr/include/libdrm -I$(SUPERDRASTIC_RC)/include -I$(SUPERDRASTIC_RC)/src -Isrc/third_party/stb \
				-c "$$1" -o "$$out"' _ {} && \
		$(TARGET_CC) $(SUPERDRASTIC_CFLAGS) -O2 -shared -fPIC -o libsuperdrastic.so obj/*.o $(TARGET_LDFLAGS) -ldrm -lz -lpthread -lm
	$(SUPERDRASTIC_BUILD_VM)
endef

define SUPERDRASTIC_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(@D)/libsuperdrastic-vm.so $(TARGET_DIR)/usr/lib/superdrastic/libsuperdrastic-vm.so
	$(INSTALL) -D -m 0755 $(@D)/libsuperdrastic.so $(TARGET_DIR)/usr/lib/superdrastic/libsuperdrastic.so
	$(INSTALL) -D -m 0755 $(@D)/runner/superdrastic-run $(TARGET_DIR)/usr/lib/superdrastic/superdrastic-run
	mkdir -p $(TARGET_DIR)/usr/lib/superdrastic/shaders
	cp $(@D)/shaders/*.frag $(TARGET_DIR)/usr/lib/superdrastic/shaders/
	cp $(@D)/VERSION $(TARGET_DIR)/usr/lib/superdrastic/VERSION
endef

$(eval $(generic-package))
