import React from 'react';
import {Composition} from 'remotion';
import {CONTOH, Lily, Timeline} from './Lily';

export const Root: React.FC = () => (
  <Composition
    id="Lily"
    component={Lily}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={90}
    defaultProps={CONTOH}
    calculateMetadata={({props}: {props: Timeline}) => ({
      durationInFrames: Math.ceil(props.durasi * props.fps),
      fps: props.fps,
      width: props.lebar,
      height: props.tinggi,
    })}
  />
);
