# KPipeWire 6.8.4, patched for Spectacle screen recording

* `fps.patch` – frame times are whole milliseconds, so 60 Hz frames 16 ms apart
  were dropped (about 40 fps at best).
* `color.patch` – GPU recordings were BT.601 and unlabelled; now BT.709 and labelled.

Only `libKPipeWireRecord` is used, from `~/.local/lib/spectacle-fps`, through
`LD_LIBRARY_PATH` in Spectacle's D-Bus service files. After a KPipeWire upgrade
remove that folder (it would shadow the new library) or rebuild from the new source.
