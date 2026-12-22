include $(TOPDIR)/rules.mk

PKG_NAME:=maofan-istoreos
PKG_VERSION:=1.3.4
PKG_RELEASE:=1
PKG_LICENSE:=Apache-2.0
PKGARCH:=all

STUN_VERSION:=1.3.2
STUN_URL:=https://github.com/huladabang/luci-theme-maofan/releases/download/v$(STUN_VERSION)

include $(INCLUDE_DIR)/package.mk

define Package/maofan-istoreos
  SECTION:=luci
  CATEGORY:=LuCI
  TITLE:=MaoFan dashboard and theme all-in-one package for iStoreOS
  URL:=https://github.com/xtc6688/luci-theme-maofan
  DEPENDS:=+luci-base +rpcd +ucode +ucode-mod-fs +ucode-mod-ubus +ucode-mod-uci
endef

define Package/maofan-istoreos/description
  MaoFan dashboard, theme, telemetry collector and multi-arch STUN probe
  in a single iStoreOS/opkg/apk package.
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)/maofan-stun
	cd $(PKG_BUILD_DIR)/maofan-stun && \
		wget -q $(STUN_URL)/maofan-stun-linux-amd64 && \
		wget -q $(STUN_URL)/maofan-stun-linux-386 && \
		wget -q $(STUN_URL)/maofan-stun-linux-arm64 && \
		wget -q $(STUN_URL)/maofan-stun-linux-armv7 && \
		wget -q $(STUN_URL)/maofan-stun-linux-mips && \
		wget -q $(STUN_URL)/maofan-stun-linux-mipsel && \
		wget -q $(STUN_URL)/maofan-stun-linux-riscv64 && \
		echo "579c03912047c70a38f00509ea26bde78498da6013bc1e39d7375cec669fb3ae  maofan-stun-linux-amd64" > SHA256SUMS && \
		echo "f26825e3c89b00333e4718846bd0ae9e0243553eaeb9ad2164ea06c2ff289929  maofan-stun-linux-386" >> SHA256SUMS && \
		echo "e6497494610f0acac4e0a36a36ee91b84889eea4edff85dc61e28d0237bbca15  maofan-stun-linux-arm64" >> SHA256SUMS && \
		echo "b204634ff681e511bd10cff0133692c6d51068f073059f63cfa37dac10bca77b  maofan-stun-linux-armv7" >> SHA256SUMS && \
		echo "7795cb462efe5d136729235f8f412da39e7d80b7127502af9b142bc9d3d40691  maofan-stun-linux-mips" >> SHA256SUMS && \
		echo "867106f4d08f9cd13acf38785e3aa3dd2fca37e03de40b5541766c30b5aecd21  maofan-stun-linux-mipsel" >> SHA256SUMS && \
		echo "c0f9ccccf2fe259fccb5132f92071ff0df54347d2b9013ab7a7099a5214eed99  maofan-stun-linux-riscv64" >> SHA256SUMS && \
		sha256sum -c SHA256SUMS
endef

define Build/Compile
endef

define Package/maofan-istoreos/install
	$(CP) $(CURDIR)/../maofan-data/root/. $(1)/
	$(CP) $(CURDIR)/../luci-app-maofan/root/. $(1)/
	$(CP) $(CURDIR)/../luci-theme-maofan/root/. $(1)/

	$(INSTALL_DIR) $(1)/www
	$(CP) $(CURDIR)/../luci-app-maofan/htdocs/. $(1)/www/
	$(CP) $(CURDIR)/../luci-theme-maofan/htdocs/. $(1)/www/

	$(INSTALL_DIR) $(1)/usr/share/ucode/luci/template
	$(CP) $(CURDIR)/../luci-theme-maofan/ucode/template/. $(1)/usr/share/ucode/luci/template/

	$(INSTALL_BIN) $(CURDIR)/files/maofan-stun $(1)/usr/libexec/maofan-stun
	$(INSTALL_DIR) $(1)/usr/libexec/maofan-stun.bin
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/maofan-stun/maofan-stun-linux-* $(1)/usr/libexec/maofan-stun.bin/
endef

define Package/maofan-istoreos/conffiles
/etc/config/maofan
endef

define Package/maofan-istoreos/postinst
#!/bin/sh
[ -n "${APK_INSTROOT:-}${IPKG_INSTROOT:-}" ] && exit 0

uci -q set luci.themes.Maofan=/luci-static/maofan
uci -q set luci.main.mediaurlbase=/luci-static/maofan
uci commit luci

rm -rf /tmp/luci-indexcache* /tmp/luci-modulecache /tmp/luci-template-cache*
[ -f /usr/lib/opkg/status ] && touch /usr/lib/opkg/status 2>/dev/null || true
[ -f /lib/apk/db/installed ] && touch /lib/apk/db/installed 2>/dev/null || true
/etc/init.d/rpcd reload >/dev/null 2>&1 || true
/etc/init.d/maofan-collector enable >/dev/null 2>&1 || true
/etc/init.d/maofan-collector restart >/dev/null 2>&1 || true
exit 0
endef

define Package/maofan-istoreos/postrm
#!/bin/sh
[ -n "${APK_INSTROOT:-}${IPKG_INSTROOT:-}" ] && exit 0
[ "$1" = upgrade ] && exit 0

/etc/init.d/maofan-collector stop >/dev/null 2>&1 || true
/etc/init.d/maofan-collector disable >/dev/null 2>&1 || true

uci -q delete luci.themes.Maofan
if [ "$(uci -q get luci.main.mediaurlbase)" = /luci-static/maofan ]; then
	for theme in istore istoreos bootstrap argon; do
		if [ -d "/www/luci-static/$theme" ]; then
			uci set luci.main.mediaurlbase="/luci-static/$theme"
			break
		fi
	done
fi
uci commit luci

rm -f /tmp/maofan-history.json /tmp/maofan-history.json.new
exit 0
endef

$(eval $(call BuildPackage,maofan-istoreos))
