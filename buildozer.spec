[app]
title = Turtly Admin
package.name = turtlyadmin
package.domain = org.uct
version = 0.1.0
android.numeric_version = 1

source.dir = .
source.include_exts = py,png,jpg,jpeg,webp,svg,kv,atlas,json,ttf,otf,txt
source.exclude_dirs = .git,.github,.venv,venv,env,__pycache__,.buildozer,bin,build,dist,tests,android_build,artifacts,.vscode
source.exclude_exts = md,pem,key,keystore,jks,p12,pfx,env,log,apk,zip,tmp
source.exclude_patterns = requirements*.txt,*.local.*,*.backup.*,data/analytics_events.json
icon.filename = assets/logo.png
presplash.filename = assets/logo.png

requirements = python3==3.14.2,hostpython3==3.14.2,kivy==2.3.2,kivymd==2.0.0,pillow,materialyoucolor==3.0.3,materialshapes==0.3,pycairo,asyncgui==0.6.3,asynckivy==0.6.4,exceptiongroup,requests==2.34.2,certifi,charset-normalizer,idna,urllib3,tzdata==2026.6,android,pyjnius
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 35
android.minapi = 26
android.ndk_api = 26
android.ndk = 28c
android.archs = arm64-v8a
android.debug_artifact = apk
android.allow_backup = False
android.accept_sdk_license = True
android.skip_update = True
android.add_resources = android_build/network_security.xml:xml/turtly_network.xml
android.extra_manifest_application_arguments = android_build/application_attributes.xml

p4a.bootstrap = sdl2
p4a.branch = v2026.05.09
p4a.commit = 58d21141f17c889bf8585f5665921d72028f8831
p4a.source_dir = .buildozer/p4a-turtly
p4a.hook = android_build/hook.py

[buildozer]
log_level = 2
warn_on_root = 1
