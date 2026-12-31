################################################################################
#
# raofflineproxy
#
################################################################################

RAOFFLINEPROXY_VERSION = 3.3.0-alpha1
RAOFFLINEPROXY_SITE = $(call github,misantronic,RAOfflineProxy,v$(RAOFFLINEPROXY_VERSION))
RAOFFLINEPROXY_LICENSE = GPL-3.0
RAOFFLINEPROXY_LICENSE_FILES = LICENSE
RAOFFLINEPROXY_DEPENDENCIES = python3 ca-certificates

define RAOFFLINEPROXY_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0644 $(RAOFFLINEPROXY_PKGDIR)/hall.py $(TARGET_DIR)/usr/lib/folio-ra/hall.py
	cd $(@D)/linux && find raofflineproxy -name '*.py' -exec $(INSTALL) -D -m 0644 {} $(TARGET_DIR)/usr/lib/folio-ra/{} \;
	$(INSTALL) -m 0644 $(@D)/LICENSE $(TARGET_DIR)/usr/lib/folio-ra/LICENSE
endef

$(eval $(generic-package))
