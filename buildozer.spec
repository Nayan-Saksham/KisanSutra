[app]
title = Kisan Sutra
package.name = kisansutra
package.domain = org.kisansutra
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 0.1
icon.filename = %(source.dir)s/icon.png
requirements = python3,kivy,requests,certifi,urllib3,charset-normalizer,idna
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,RECORD_AUDIO,CAMERA,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,SEND_SMS
android.api = 33
android.minapi = 21
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
