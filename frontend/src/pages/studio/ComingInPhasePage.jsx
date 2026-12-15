import React from "react";
import { SectionHeader, StateNotice } from "../../components/ui/Primitives";

export default function ComingInPhasePage({ title, phase, description }) {
  return (
    <div className="space-y-6">
      <SectionHeader eyebrow={`Scheduled · ${phase}`} title={title} description={description} />
      <StateNotice
        type="empty"
        title={`${title} will be built in ${phase}`}
        message="This module is part of the phased frontend redesign plan and will connect directly to the corresponding backend APIs."
      />
    </div>
  );
}
