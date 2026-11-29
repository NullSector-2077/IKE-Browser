registerPaint("npl", class { paint(ctx, size) { ctx.fillStyle = typeof navigator === "undefined" ? "green" : "red"; ctx.fillRect(0, 0, size.width, size.height); } });
