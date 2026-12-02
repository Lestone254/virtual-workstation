# Virtual Workstation

A web portal that gives each user their own Windows virtual machine, run on a Linux host with KVM, and lets them use it from the browser. No VNC client to install: the desktop streams into the page through noVNC.

## Features

- **One VM per user,** cloned in seconds from a template disk (qcow2 backing file), with 2 GB RAM and 1 vCPU.
- **Start, stop and open the console** from the dashboard; the console can go full screen.
- **Admin panel** to see every VM and start or stop any of them.
- **Chat:** a global room plus direct messages between users, with unread notifications.
- Tailwind CSS UI with HTMX for live updates.

## How it works

`vms/libvirt_utils.py` talks to libvirt (`qemu:///system`). Creating a VM makes a copy-on-write disk from the template with `qemu-img`, defines a KVM domain with a VNC display on the next free port from 5900, and starts it. Opening the console starts `websockify` on port 6080 pointing at that VNC port, and the page loads noVNC's `vnc_lite.html`.

## Requirements

- Linux with KVM, `libvirtd`, `qemu-img` and the `default` libvirt network
- A Windows template disk at `/var/lib/libvirt/images/win-ml-template.qcow2` (path set in `vms/libvirt_utils.py`)
- `websockify` and noVNC on the host
- Python 3.12 and Node.js (for Tailwind)

## Run it

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py tailwind install
python manage.py tailwind dev
```

The Django user needs permission to use libvirt (for example, membership of the `libvirt` group).

To reach it from outside your network, add your tunnel or domain to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` in `vmportal/settings.py`.

## Stack

Django 5.2, libvirt-python, QEMU/KVM, websockify + noVNC, django-htmx, django-tailwind.
