import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

type SceneKind =
  | "opening"
  | "dashboard"
  | "clients"
  | "payments"
  | "groups"
  | "commissions"
  | "claims"
  | "reports"
  | "closing";

type Scene = {
  start: number;
  end: number;
  kicker: string;
  title: string;
  body: string;
  feature: string;
  kind: SceneKind;
  color: string;
};

const scenes: Scene[] = [
  {
    start: 0,
    end: 5,
    kicker: "Funeral assurance management",
    title: "Everything in one calm system",
    body: "Clients, payments, stop orders, commissions, claims, reports and backups.",
    feature: "Know who is covered, who paid, and what needs attention.",
    kind: "opening",
    color: "#1d7077",
  },
  {
    start: 5,
    end: 10,
    kicker: "Management dashboard",
    title: "See the business clearly",
    body: "Key totals, recent payments, commissions payable and case activity at a glance.",
    feature: "Real-time visibility for owners and managers.",
    kind: "dashboard",
    color: "#587c6f",
  },
  {
    start: 10,
    end: 16,
    kicker: "Client records",
    title: "Serve policyholders faster",
    body: "Search clients, open profiles, and keep policy details, dependents and documents together.",
    feature: "One complete customer record.",
    kind: "clients",
    color: "#39618a",
  },
  {
    start: 16,
    end: 22,
    kicker: "Premiums and receipts",
    title: "Track every payment",
    body: "Capture premiums, keep a full history, and open receipts for printing or filing.",
    feature: "Better proof of payment and cleaner records.",
    kind: "payments",
    color: "#cd9a40",
  },
  {
    start: 22,
    end: 28,
    kicker: "Groups and stop orders",
    title: "Reconcile bulk payments",
    body: "Organize workplaces, churches and associations, then allocate group payments accurately.",
    feature: "Shortfalls and overpayments are easy to spot.",
    kind: "groups",
    color: "#1d7077",
  },
  {
    start: 28,
    end: 34,
    kicker: "Agent commissions",
    title: "Control commission payouts",
    body: "Calculate month one, month two, months three to six, and paid commission status.",
    feature: "Clear figures before agents are paid.",
    kind: "commissions",
    color: "#d15b4f",
  },
  {
    start: 34,
    end: 40,
    kicker: "Claims and funeral cases",
    title: "Manage service with confidence",
    body: "Track served and scheduled cases with eligibility checks for active, lapsed or waiting policies.",
    feature: "Fewer mistakes when families need help most.",
    kind: "claims",
    color: "#587c6f",
  },
  {
    start: 40,
    end: 45,
    kicker: "Reports and backups",
    title: "Export what management needs",
    body: "Filter payment, client, commission and case reports, then export CSV backups.",
    feature: "Useful figures outside the system too.",
    kind: "reports",
    color: "#39618a",
  },
  {
    start: 45,
    end: 48,
    kicker: "Ready for daily operations",
    title: "Faster service. Clearer records. Stronger decisions.",
    body: "A practical system for funeral assurance teams.",
    feature: "Funeral Assurance Management System",
    kind: "closing",
    color: "#1d7077",
  },
];

const palette = {
  ink: "#1c232b",
  paper: "#f6f8f4",
  mist: "#e0e8e5",
  line: "#d0dad7",
  soft: "#eef3ef",
  white: "#ffffff",
  text: "#4d565d",
  teal: "#1d7077",
  sage: "#587c6f",
  gold: "#cd9a40",
  coral: "#d15b4f",
  blue: "#39618a",
};

const clamp = {
  extrapolateLeft: "clamp" as const,
  extrapolateRight: "clamp" as const,
};

const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
const easeInOut = Easing.bezier(0.45, 0, 0.55, 1);

const textStyle: React.CSSProperties = {
  fontFamily: "Segoe UI, Arial, sans-serif",
  letterSpacing: 0,
};

const fade = (frame: number, fps: number, duration: number) => {
  const enter = interpolate(frame, [0, 0.8 * fps], [0, 1], {
    ...clamp,
    easing: easeOut,
  });
  const exit = interpolate(frame, [duration - 0.75 * fps, duration], [1, 0], {
    ...clamp,
    easing: easeInOut,
  });
  return Math.min(enter, exit);
};

export const FuneralSystemPromo = () => {
  const { fps, durationInFrames } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: palette.paper, ...textStyle }}>
      <AnimatedBackdrop />
      <Header />
      <ProgressRail />
      {scenes.map((scene, index) => {
        const from = scene.start * fps;
        const duration = (scene.end - scene.start) * fps;
        return (
          <Sequence
            key={scene.kind}
            from={from}
            durationInFrames={duration}
            premountFor={fps}
          >
            <SceneView scene={scene} index={index} duration={duration} />
          </Sequence>
        );
      })}
      <Sequence from={0} durationInFrames={durationInFrames} premountFor={fps}>
        <Audio src={staticFile("funeral_system_promo_music.wav")} volume={0.08} />
      </Sequence>
      <Sequence from={12} durationInFrames={durationInFrames - 12} premountFor={fps}>
        <Audio src={staticFile("funeral_system_voiceover.wav")} volume={1} />
      </Sequence>
    </AbsoluteFill>
  );
};

const AnimatedBackdrop = () => {
  const frame = useCurrentFrame();
  const slow = interpolate(frame, [0, 1440], [0, 1], clamp);

  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "linear-gradient(135deg, #f6f8f4 0%, #eef3ef 38%, #f7f0df 69%, #f4f6fb 100%)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: -80 + slow * 120,
          top: 102,
          width: 520,
          height: 520,
          transform: "rotate(-12deg)",
          backgroundColor: "rgba(29, 112, 119, 0.08)",
        }}
      />
      <div
        style={{
          position: "absolute",
          right: -120 + slow * 80,
          bottom: -100,
          width: 680,
          height: 330,
          transform: "rotate(8deg)",
          backgroundColor: "rgba(205, 154, 64, 0.16)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: 0,
          height: 92,
          backgroundColor: "rgba(255,255,255,0.62)",
          borderTop: `1px solid ${palette.line}`,
        }}
      />
    </AbsoluteFill>
  );
};

const Header = () => (
  <div
    style={{
      position: "absolute",
      top: 34,
      left: 54,
      right: 54,
      height: 54,
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      color: palette.ink,
      zIndex: 5,
    }}
  >
    <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
      <LogoMark size={44} />
      <div>
        <div style={{ fontSize: 20, fontWeight: 800 }}>Funeral Assurance</div>
        <div style={{ fontSize: 13, color: palette.text }}>Management System</div>
      </div>
    </div>
    <div style={{ fontSize: 15, color: palette.text }}>Clients | Payments | Claims | Reports</div>
  </div>
);

const LogoMark = ({ size }: { size: number }) => (
  <Img
    src={staticFile("funeral-system-logo.svg")}
    style={{
      width: size,
      height: size,
      objectFit: "contain",
      filter: "drop-shadow(0 8px 16px rgba(28, 35, 43, 0.12))",
    }}
  />
);

const ProgressRail = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const width = interpolate(frame, [0, durationInFrames], [0, 1], clamp);

  return (
    <div
      style={{
        position: "absolute",
        left: 54,
        right: 54,
        bottom: 37,
        height: 18,
        zIndex: 10,
      }}
    >
      <div style={{ height: 4, backgroundColor: "#dfe7e3", borderRadius: 4 }}>
        <div
          style={{
            height: 4,
            width: `${width * 100}%`,
            backgroundColor: palette.teal,
            borderRadius: 4,
          }}
        />
      </div>
      <div
        style={{
          marginTop: 8,
          display: "grid",
          gridTemplateColumns: `repeat(${scenes.length}, 1fr)`,
          gap: 8,
          fontSize: 10,
          color: "#68747a",
        }}
      >
        {scenes.map((scene) => (
          <div key={scene.kind} style={{ overflow: "hidden", whiteSpace: "nowrap" }}>
            {scene.kicker}
          </div>
        ))}
      </div>
    </div>
  );
};

const SceneView = ({
  scene,
  index,
  duration,
}: {
  scene: Scene;
  index: number;
  duration: number;
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const visibility = fade(frame, fps, duration);
  const lift = interpolate(visibility, [0, 1], [24, 0], clamp);
  const scale = interpolate(visibility, [0, 1], [0.985, 1], clamp);
  const panelX = interpolate(visibility, [0, 1], [52, 0], clamp);

  const isBookend = scene.kind === "opening" || scene.kind === "closing";

  return (
    <AbsoluteFill
      style={{
        opacity: visibility,
        transform: `translateY(${lift}px) scale(${scale})`,
        padding: "116px 54px 96px",
      }}
    >
      {isBookend ? (
        <Bookend scene={scene} />
      ) : (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "510px 1fr",
            gap: 46,
            height: "100%",
            alignItems: "center",
          }}
        >
          <TextBlock scene={scene} index={index} />
          <div style={{ transform: `translateX(${panelX}px)` }}>
            <SystemWindow scene={scene} />
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};

const TextBlock = ({ scene, index }: { scene: Scene; index: number }) => {
  return (
    <div style={{ width: 510 }}>
      <div style={{ color: scene.color, fontSize: 22, fontWeight: 800, marginBottom: 18 }}>
        {String(index + 1).padStart(2, "0")} / {scene.kicker}
      </div>
      <h1
        style={{
          margin: 0,
          color: palette.ink,
          fontSize: 58,
          lineHeight: 1.02,
          fontWeight: 850,
          maxWidth: 500,
        }}
      >
        {scene.title}
      </h1>
      <p
        style={{
          margin: "24px 0 0",
          color: palette.text,
          fontSize: 27,
          lineHeight: 1.33,
          maxWidth: 484,
        }}
      >
        {scene.body}
      </p>
      <div
        style={{
          marginTop: 30,
          backgroundColor: scene.color,
          color: palette.white,
          borderRadius: 8,
          padding: "18px 22px",
          fontSize: 22,
          lineHeight: 1.25,
          fontWeight: 700,
          width: 452,
        }}
      >
        {scene.feature}
      </div>
    </div>
  );
};

const Bookend = ({ scene }: { scene: Scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const reveal = interpolate(frame, [0, 1.15 * fps], [0, 1], {
    ...clamp,
    easing: easeOut,
  });
  const cards = interpolate(frame, [0.8 * fps, 2.0 * fps], [0, 1], {
    ...clamp,
    easing: easeOut,
  });

  return (
    <div
      style={{
        height: "100%",
        display: "grid",
        gridTemplateColumns: "1fr 470px",
        gap: 54,
        alignItems: "center",
      }}
    >
      <div>
        <div style={{ color: scene.color, fontSize: 24, fontWeight: 850, marginBottom: 20 }}>
          {scene.kicker}
        </div>
        <h1
          style={{
            margin: 0,
            color: palette.ink,
            fontSize: scene.kind === "closing" ? 60 : 72,
            lineHeight: 1.02,
            fontWeight: 900,
            maxWidth: 740,
            transform: `translateY(${(1 - reveal) * 22}px)`,
          }}
        >
          {scene.title}
        </h1>
        <p
          style={{
            margin: "28px 0 0",
            color: palette.text,
            fontSize: 28,
            lineHeight: 1.35,
            maxWidth: 720,
          }}
        >
          {scene.body}
        </p>
      </div>
      <div
        style={{
          display: "grid",
          gap: 14,
          transform: `translateX(${(1 - cards) * 36}px)`,
          opacity: cards,
        }}
      >
        <div style={{ display: "flex", justifyContent: "center", marginBottom: 8 }}>
          <LogoMark size={92} />
        </div>
        {["Clients", "Payments", "Stop orders", "Commissions", "Claims", "Reports"].map(
          (item, idx) => (
            <div
              key={item}
              style={{
                backgroundColor: palette.white,
                border: `1px solid ${palette.line}`,
                borderRadius: 8,
                padding: "18px 20px",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                boxShadow: "0 14px 34px rgba(28, 35, 43, 0.08)",
              }}
            >
              <span style={{ color: palette.ink, fontSize: 23, fontWeight: 800 }}>{item}</span>
              <span style={{ color: [palette.teal, palette.gold, palette.blue][idx % 3], fontSize: 22 }}>
                ready
              </span>
            </div>
          ),
        )}
      </div>
    </div>
  );
};

const SystemWindow = ({ scene }: { scene: Scene }) => {
  return (
    <div
      style={{
        width: 615,
        height: 448,
        backgroundColor: palette.white,
        border: `1px solid ${palette.line}`,
        borderRadius: 8,
        boxShadow: "0 24px 60px rgba(28, 35, 43, 0.16)",
        overflow: "hidden",
      }}
    >
      <WindowChrome title={scene.kicker} color={scene.color} />
      <div style={{ display: "grid", gridTemplateColumns: "150px 1fr", height: 394 }}>
        <Sidebar active={scene.kind} color={scene.color} />
        <div style={{ padding: 24, backgroundColor: "#fbfcfa" }}>
          <ModuleView scene={scene} />
        </div>
      </div>
    </div>
  );
};

const WindowChrome = ({ title, color }: { title: string; color: string }) => (
  <div
    style={{
      height: 54,
      backgroundColor: palette.soft,
      borderBottom: `1px solid ${palette.line}`,
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      padding: "0 18px",
    }}
  >
    <div style={{ display: "flex", gap: 8 }}>
      {[palette.coral, palette.gold, palette.sage].map((dot) => (
        <div key={dot} style={{ width: 12, height: 12, borderRadius: 6, backgroundColor: dot }} />
      ))}
    </div>
    <div style={{ color, fontSize: 15, fontWeight: 800 }}>{title}</div>
  </div>
);

const Sidebar = ({ active, color }: { active: SceneKind; color: string }) => {
  const items: { label: string; kind: SceneKind }[] = [
    { label: "Dashboard", kind: "dashboard" },
    { label: "Clients", kind: "clients" },
    { label: "Payments", kind: "payments" },
    { label: "Groups", kind: "groups" },
    { label: "Commissions", kind: "commissions" },
    { label: "Claims", kind: "claims" },
    { label: "Reports", kind: "reports" },
  ];

  return (
    <div
      style={{
        borderRight: `1px solid ${palette.line}`,
        backgroundColor: "#f3f6f2",
        padding: "18px 12px",
      }}
    >
      {items.map((item) => {
        const isActive = item.kind === active;
        return (
          <div
            key={item.kind}
            style={{
              height: 38,
              borderRadius: 7,
              padding: "0 11px",
              display: "flex",
              alignItems: "center",
              backgroundColor: isActive ? color : "transparent",
              color: isActive ? palette.white : palette.text,
              fontWeight: isActive ? 800 : 650,
              fontSize: 14,
              marginBottom: 6,
            }}
          >
            {item.label}
          </div>
        );
      })}
    </div>
  );
};

const ModuleView = ({ scene }: { scene: Scene }) => {
  if (scene.kind === "dashboard") {
    return <Dashboard color={scene.color} />;
  }
  if (scene.kind === "clients") {
    return <Clients color={scene.color} />;
  }
  if (scene.kind === "payments") {
    return <Payments color={scene.color} />;
  }
  if (scene.kind === "groups") {
    return <Groups color={scene.color} />;
  }
  if (scene.kind === "commissions") {
    return <Commissions color={scene.color} />;
  }
  if (scene.kind === "claims") {
    return <Claims color={scene.color} />;
  }
  return <Reports color={scene.color} />;
};

const PanelTitle = ({ title, action }: { title: string; action: string }) => (
  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
    <div style={{ color: palette.ink, fontSize: 22, fontWeight: 850 }}>{title}</div>
    <div
      style={{
        borderRadius: 7,
        backgroundColor: "#edf4f2",
        color: palette.teal,
        padding: "8px 10px",
        fontSize: 12,
        fontWeight: 800,
      }}
    >
      {action}
    </div>
  </div>
);

const Dashboard = ({ color }: { color: string }) => {
  const metrics = [
    ["Active clients", "1,284"],
    ["This month", "ZIG 92,450"],
    ["Commissions", "ZIG 11,830"],
    ["Open cases", "14"],
  ];

  return (
    <div>
      <PanelTitle title="Business overview" action="Live view" />
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginTop: 18 }}>
        {metrics.map(([label, value], idx) => (
          <Metric key={label} label={label} value={value} color={idx === 0 ? color : palette.ink} />
        ))}
      </div>
      <div style={{ marginTop: 18 }}>
        <Bars color={color} />
      </div>
    </div>
  );
};

const Metric = ({ label, value, color }: { label: string; value: string; color: string }) => (
  <div
    style={{
      backgroundColor: palette.white,
      border: `1px solid ${palette.line}`,
      borderRadius: 8,
      padding: "15px 16px",
      height: 82,
    }}
  >
    <div style={{ color: palette.text, fontSize: 13, marginBottom: 8 }}>{label}</div>
    <div style={{ color, fontSize: 25, fontWeight: 850 }}>{value}</div>
  </div>
);

const Bars = ({ color }: { color: string }) => {
  const frame = useCurrentFrame();
  const values = [0.54, 0.78, 0.63, 0.88, 0.72, 0.94];

  return (
    <div
      style={{
        height: 116,
        backgroundColor: palette.white,
        border: `1px solid ${palette.line}`,
        borderRadius: 8,
        padding: "18px 20px",
        display: "flex",
        alignItems: "end",
        gap: 18,
      }}
    >
      {values.map((value, index) => {
        const grow = interpolate(frame, [index * 5, 36 + index * 5], [0.2, value], {
          ...clamp,
          easing: easeOut,
        });
        return (
          <div
            key={index}
            style={{
              width: 42,
              height: `${grow * 100}%`,
              backgroundColor: index === values.length - 1 ? color : "#cad8d2",
              borderRadius: 6,
            }}
          />
        );
      })}
    </div>
  );
};

const Clients = ({ color }: { color: string }) => (
  <TableShell
    title="Policyholders"
    action="Search client"
    color={color}
    headers={["Client", "Policy", "Status"]}
    rows={[
      ["Rudo M.", "Family Cover", "Active"],
      ["Tafadzwa K.", "Extended", "Waiting"],
      ["Nyasha H.", "Parent Cover", "Lapsed"],
      ["Kudakwashe T.", "Individual", "Active"],
    ]}
  />
);

const Payments = ({ color }: { color: string }) => (
  <TableShell
    title="Premium payments"
    action="Open receipt"
    color={color}
    headers={["Client", "Amount", "Receipt"]}
    rows={[
      ["Rudo M.", "ZIG 240", "Ready"],
      ["Kudakwashe T.", "ZIG 180", "Ready"],
      ["Group batch", "ZIG 8,920", "Allocated"],
      ["Nyasha H.", "ZIG 210", "History"],
    ]}
  />
);

const Groups = ({ color }: { color: string }) => (
  <div>
    <PanelTitle title="Stop-order groups" action="Allocate batch" />
    <div style={{ marginTop: 18, display: "grid", gap: 12 }}>
      {[
        ["Ministry Stop Order", "Received ZIG 24,100", "variance zero"],
        ["Church Association", "Received ZIG 9,460", "shortfall ZIG 180"],
        ["Workplace Payroll", "Received ZIG 15,830", "overpaid ZIG 220"],
      ].map(([name, total, note], index) => (
        <div
          key={name}
          style={{
            backgroundColor: palette.white,
            border: `1px solid ${palette.line}`,
            borderRadius: 8,
            padding: "16px 18px",
            display: "grid",
            gridTemplateColumns: "1fr 150px",
            gap: 12,
          }}
        >
          <div>
            <div style={{ color: palette.ink, fontSize: 18, fontWeight: 820 }}>{name}</div>
            <div style={{ color: palette.text, marginTop: 6, fontSize: 14 }}>{total}</div>
          </div>
          <div
            style={{
              borderRadius: 7,
              backgroundColor: index === 0 ? "#edf4f2" : "#fff5df",
              color: index === 0 ? color : palette.gold,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontWeight: 850,
              fontSize: 13,
              textAlign: "center",
            }}
          >
            {note}
          </div>
        </div>
      ))}
    </div>
  </div>
);

const Commissions = ({ color }: { color: string }) => (
  <TableShell
    title="Agent commissions"
    action="Mark paid"
    color={color}
    headers={["Agent", "Month", "Commission"]}
    rows={[
      ["T. Amadhila", "Month 1", "50%"],
      ["L. Jansen", "Month 2", "50%"],
      ["K. Simon", "Month 4", "25%"],
      ["P. Moses", "Month 7", "0%"],
    ]}
  />
);

const Claims = ({ color }: { color: string }) => (
  <TableShell
    title="Funeral cases"
    action="Check eligibility"
    color={color}
    headers={["Case", "Service", "Eligibility"]}
    rows={[
      ["Main member", "Scheduled", "Active"],
      ["Dependent", "Served", "Covered"],
      ["Parent", "Pending", "Waiting"],
      ["Spouse", "Review", "Lapsed"],
    ]}
  />
);

const Reports = ({ color }: { color: string }) => (
  <div>
    <PanelTitle title="Reports and backups" action="Export CSV" />
    <div style={{ marginTop: 20, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
      {["Payments", "Clients", "Cases", "Commissions", "Groups", "Backups"].map((item, idx) => (
        <div
          key={item}
          style={{
            height: 76,
            backgroundColor: palette.white,
            border: `1px solid ${palette.line}`,
            borderRadius: 8,
            padding: 16,
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <span style={{ color: palette.ink, fontSize: 18, fontWeight: 820 }}>{item}</span>
          <span style={{ color: idx % 2 === 0 ? color : palette.gold, fontWeight: 850 }}>CSV</span>
        </div>
      ))}
    </div>
  </div>
);

const TableShell = ({
  title,
  action,
  color,
  headers,
  rows,
}: {
  title: string;
  action: string;
  color: string;
  headers: string[];
  rows: string[][];
}) => {
  const frame = useCurrentFrame();

  return (
    <div>
      <PanelTitle title={title} action={action} />
      <div
        style={{
          marginTop: 18,
          backgroundColor: palette.white,
          border: `1px solid ${palette.line}`,
          borderRadius: 8,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1.35fr 1fr 0.9fr",
            backgroundColor: "#edf2ef",
            color: palette.text,
            fontSize: 13,
            fontWeight: 850,
          }}
        >
          {headers.map((header) => (
            <div key={header} style={{ padding: "13px 14px" }}>
              {header}
            </div>
          ))}
        </div>
        {rows.map((row, index) => {
          const rowIn = interpolate(frame, [index * 6, 22 + index * 6], [0, 1], {
            ...clamp,
            easing: easeOut,
          });
          return (
            <div
              key={row.join("-")}
              style={{
                display: "grid",
                gridTemplateColumns: "1.35fr 1fr 0.9fr",
                borderTop: `1px solid ${palette.line}`,
                opacity: rowIn,
                transform: `translateX(${(1 - rowIn) * 16}px)`,
                color: palette.ink,
                fontSize: 15,
              }}
            >
              {row.map((cell, cellIndex) => (
                <div
                  key={`${cell}-${cellIndex}`}
                  style={{
                    padding: "15px 14px",
                    fontWeight: cellIndex === 0 ? 800 : 650,
                    color: cellIndex === 2 ? color : undefined,
                  }}
                >
                  {cell}
                </div>
              ))}
            </div>
          );
        })}
      </div>
    </div>
  );
};
