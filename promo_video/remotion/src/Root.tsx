import { Composition } from "remotion";
import { FuneralSystemPromo } from "./FuneralSystemPromo";

export const FPS = 30;
export const WIDTH = 1280;
export const HEIGHT = 720;
export const DURATION_IN_FRAMES = 48 * FPS;

export const RemotionRoot = () => {
  return (
    <Composition
      id="FuneralSystemPromo"
      component={FuneralSystemPromo}
      durationInFrames={DURATION_IN_FRAMES}
      fps={FPS}
      width={WIDTH}
      height={HEIGHT}
    />
  );
};
