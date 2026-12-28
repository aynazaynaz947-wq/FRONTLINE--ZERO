[app]
title = FRONTLINE ZERO
package.name = frontlinezero
package.domain = org.frontline
source.dir = .
source.include_exts = py,png,ttf,wav
source.exclude_dirs = tests,tools
version = 2.2
icon.filename = %(source.dir)s/assets/icon.png
requirements = python3,kivy==2.3.1,arabic-reshaper,python-bidi==0.4.2,six
orientation = landscape
fullscreen = 1
android.permissions = INTERNET
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.api = 35
android.skip_update = True
[buildozer]
log_level = 2
