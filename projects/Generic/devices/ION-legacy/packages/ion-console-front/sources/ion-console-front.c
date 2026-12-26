// SPDX-License-Identifier: GPL-2.0-only
/*
 * The boot entry uses fbcon=map:1, which keeps the console off the screen so
 * that nothing is written over the boot splash. Map it back to /dev/fb0.
 */
#include <fcntl.h>
#include <linux/fb.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(void)
{
	struct fb_con2fbmap map = { .console = 1, .framebuffer = 0 };
	int ret, fd = open("/dev/fb0", O_RDWR | O_CLOEXEC);

	if (fd < 0) {
		perror("/dev/fb0");
		return 1;
	}
	ret = ioctl(fd, FBIOPUT_CON2FBMAP, &map);
	if (ret)
		perror("FBIOPUT_CON2FBMAP");
	close(fd);
	return ret ? 1 : 0;
}
