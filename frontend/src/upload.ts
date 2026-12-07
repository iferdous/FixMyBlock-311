import { ApiClientError } from "./apiError";

// Leave room for multipart fields and headers under the hosting ingress limit.
const HOSTED_PHOTO_BYTES = 4 * 1024 * 1024;
const API_MAX_SIDE = 4000;
const RESIZED_MAX_SIDE = 1600;
const PNG_SIGNATURE = 0x89504e47;
const ANIMATION_CONTROL = 0x6163544c;
const IMAGE_DATA = 0x49444154;

async function isAnimatedPng(photo: Blob): Promise<boolean> {
  const png = new DataView(await photo.arrayBuffer());
  if (png.byteLength < 8 || png.getUint32(0) !== PNG_SIGNATURE) return false;
  // An APNG must declare animation before its first image-data chunk.
  for (let offset = 8; offset + 12 <= png.byteLength;) {
    const type = png.getUint32(offset + 4);
    if (type === ANIMATION_CONTROL) return true;
    if (type === IMAGE_DATA) return false;
    offset += 12 + png.getUint32(offset);
  }
  return false;
}

export async function prepareHostedPhoto(photo: Blob, filename: string) {
  try {
    const bitmap = await createImageBitmap(photo);
    try {
      const longestSide = Math.max(bitmap.width, bitmap.height);
      if (photo.size <= HOSTED_PHOTO_BYTES && longestSide <= API_MAX_SIDE) {
        return { photo, filename };
      }
      if ((photo.type === "image/png" || /\.png$/i.test(filename)) && await isAnimatedPng(photo)) {
        throw new Error("Animated images cannot be resized for this upload.");
      }
      const scale = Math.min(1, RESIZED_MAX_SIDE / longestSide);
      const canvas = document.createElement("canvas");
      canvas.width = Math.max(1, Math.round(bitmap.width * scale));
      canvas.height = Math.max(1, Math.round(bitmap.height * scale));
      const context = canvas.getContext("2d", { alpha: false });
      if (!context) throw new Error("Photo resizing is unavailable.");
      context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      const resized = await new Promise<Blob | null>((resolve) => {
        canvas.toBlob(resolve, "image/jpeg", 0.88);
      });
      if (!resized || resized.type !== "image/jpeg" || resized.size > HOSTED_PHOTO_BYTES) {
        throw new Error("Could not fit the photo within the upload limit.");
      }
      return { photo: resized, filename: "photo.jpg" };
    } finally {
      bitmap.close();
    }
  } catch {
    throw new ApiClientError(0, "PHOTO_PREPARATION_FAILED", "We couldn't prepare that photo. Try a still JPEG or PNG under 10 MB.");
  }
}
