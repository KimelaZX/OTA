### Device info ###
`devices/<codename>.json`, on the `cnb` branch only. Add it once per device and edit it only when something changes.
```
{
  "response": [
    {
      "maintainer": "Name (nickname)",
      "currently_maintained": true/false,
      "oem": "OEM",
      "device": "Device Name",
      "forum": "https://forum link",
      "firmware": "https://firmware link",
      "paypal": "https://donation link",
      "github": "GitHub Username",
      "initial_installation_images": [
        "img files to be flashed before sideloading Synkaeon's zip"
      ],
      "extra_images": [
        "Additional img files that can be flashed"
      ]
    }
  ]
}
```

### Build info ###
`builds/<codename>.json`, on `cnb` for builds with Google Apps and on `cnb-vanilla` for builds without.
Every build generates it as `out/target/product/<codename>/<codename>.json`: copy it here, fill in `download` and push.
```
{
  "response": [
    {
      "filename": "Synkaeon-17.0-<date>-<codename>-<version>-Official.zip",
      "download": "https://direct download link",
      "timestamp": 0000000000,
      "md5": "abcdefg123456",
      "sha256": "abcdefg123456",
      "size": 123456789,
      "version": "<version>",
      "buildtype": "user/userdebug/eng"
    }
  ]
}
```
Synkaeon 1.0 reads the maintainer and links from `builds`, so the 1.0 files still carry them. The next build of a device replaces its file with the short one.

### Changelog ###
`changelogs/<codename>.txt`

The Telegram channel gets a post when a newer build with a download link is pushed.
