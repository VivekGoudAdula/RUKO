import { useState, type ReactElement } from 'react';
import { Bell, Plus, ShieldCheck } from 'lucide-react';
import { RukoLogo } from '@/components/brand/RukoLogo';
import { RukoSymbol } from '@/components/brand/RukoSymbol';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Checkbox } from '@/components/ui/Checkbox';
import { Dialog } from '@/components/ui/Dialog';
import { IconButton } from '@/components/ui/IconButton';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Skeleton } from '@/components/ui/Skeleton';
import { Spinner } from '@/components/ui/Spinner';
import { Switch } from '@/components/ui/Switch';
import { EmptyState } from '@/components/feedback/EmptyState';
import { ErrorState } from '@/components/feedback/ErrorState';

const COLOR_SWATCHES = [
  { name: 'Primary', hex: '#087F6D', cls: 'bg-primary text-white' },
  { name: 'Primary Strong', hex: '#124C43', cls: 'bg-primary-strong text-white' },
  { name: 'Background', hex: '#F8FAFC', cls: 'bg-background text-text-primary border border-border' },
  { name: 'Surface', hex: '#FFFFFF', cls: 'bg-surface text-text-primary border border-border' },
  { name: 'Success', hex: '#15803D', cls: 'bg-success text-white' },
  { name: 'Warning', hex: '#B45309', cls: 'bg-warning text-white' },
  { name: 'Danger', hex: '#DC2626', cls: 'bg-danger text-white' },
];

/**
 * Sections 1–8 of the Component Preview page: brand, tokens, typography,
 * buttons, cards/badges, inputs/selection, dialog, and loading/error states.
 */
export function PreviewPrimitivesSection(): ReactElement {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [sampleChecked, setSampleChecked] = useState(true);
  const [sampleSwitch, setSampleSwitch] = useState(false);
  const [sampleInput, setSampleInput] = useState('');
  const [sampleSelect, setSampleSelect] = useState('en-IN');

  return (
    <div className="space-y-8">
      {/* 1. Brand assets */}
      <Card>
        <CardHeader>
          <CardTitle>1. Brand Assets</CardTitle>
          <CardDescription>Original shield-waveform symbol and ruko. wordmark variants.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center gap-8">
          <RukoLogo size="lg" variant="brand" />
          <RukoLogo size="md" variant="monochrome" />
          <div className="rounded-lg bg-primary-strong p-3">
            <RukoLogo size="md" variant="inverse" />
          </div>
          <RukoSymbol size={40} variant="brand" />
        </CardContent>
      </Card>

      {/* 2. Colour tokens */}
      <Card>
        <CardHeader>
          <CardTitle>2. Colour Tokens (Light Theme Only)</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
          {COLOR_SWATCHES.map((s) => (
            <div key={s.name} className={`rounded-md p-3 text-xs font-medium ${s.cls}`}>
              <p className="font-semibold">{s.name}</p>
              <p>{s.hex}</p>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* 3. Typography */}
      <Card>
        <CardHeader>
          <CardTitle>3. Typography &amp; Regional Scripts</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <p className="font-display text-3xl font-bold">Manrope Heading — Protection begins with a voice.</p>
          <p className="text-base text-text-secondary">Inter Body — Clear, readable text for elderly users and guardians.</p>
          <p className="text-base">हिंदी: यह बातचीत असुरक्षित हो सकती है। &middot; తెలుగు: ఈ సంభాషణ సురక్షితంగా ఉండకపోవచ్చు.</p>
          <p className="text-base">தமிழ்: இந்த உரையாடல் பாதுகாப்பற்றதாக இருக்கலாம். &middot; বাংলা: এই কথোপকথনটি অনিরাপদ হতে পারে।</p>
        </CardContent>
      </Card>

      {/* 4. Buttons & IconButtons */}
      <Card>
        <CardHeader>
          <CardTitle>4. Buttons &amp; Icon Buttons</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center gap-3">
          <Button variant="primary">Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="outline">Outline</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="destructive">Destructive</Button>
          <Button size="elder">Elder Size</Button>
          <Button loading loadingText="Saving">Save</Button>
          <IconButton aria-label="Add item" icon={<Plus className="w-5 h-5" />} variant="outline" />
        </CardContent>
      </Card>

      {/* 5. Badges */}
      <Card>
        <CardHeader>
          <CardTitle>5. Semantic Badges</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2.5">
          <Badge variant="neutral">Neutral</Badge>
          <Badge variant="primary">Primary</Badge>
          <Badge variant="success" icon={<ShieldCheck className="w-3.5 h-3.5" />}>Available</Badge>
          <Badge variant="warning">Not configured</Badge>
          <Badge variant="danger">Unavailable</Badge>
          <Badge variant="info">Initializing</Badge>
        </CardContent>
      </Card>

      {/* 6. Inputs & Selection */}
      <Card>
        <CardHeader>
          <CardTitle>6. Inputs &amp; Selection Controls</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Input
            label="Sample contact label (preview only)"
            placeholder="Enter a name"
            value={sampleInput}
            onChange={(e) => { setSampleInput(e.target.value); }}
            description="No data is transmitted or stored."
          />
          <Select
            label="Sample language select"
            value={sampleSelect}
            onChange={(e) => { setSampleSelect(e.target.value); }}
            options={[
              { value: 'en-IN', label: 'English' },
              { value: 'hi-IN', label: 'हिंदी' },
              { value: 'te-IN', label: 'తెలుగు' },
            ]}
          />
          <Checkbox
            label="Sample consent checkbox (preview)"
            checked={sampleChecked}
            onChange={(e) => { setSampleChecked(e.target.checked); }}
          />
          <Switch
            label="Sample preference switch"
            checked={sampleSwitch}
            onCheckedChange={setSampleSwitch}
          />
        </CardContent>
      </Card>

      {/* 7. Dialog */}
      <Card>
        <CardHeader>
          <CardTitle>7. Accessible Dialog</CardTitle>
          <CardDescription>Radix UI modal with focus trap, Escape key, and focus restoration.</CardDescription>
        </CardHeader>
        <CardContent>
          <Button variant="outline" onClick={() => { setDialogOpen(true); }}>
            Open sample dialog
          </Button>
          <Dialog
            open={dialogOpen}
            onOpenChange={setDialogOpen}
            title="Confirm sample action"
            description="This is a UI preview dialog demonstrating focus management."
            footer={
              <>
                <Button variant="outline" onClick={() => { setDialogOpen(false); }}>
                  Cancel
                </Button>
                <Button onClick={() => { setDialogOpen(false); }}>
                  Confirm preview
                </Button>
              </>
            }
          >
            <p className="text-sm text-text-secondary">
              Press Escape or click Close to verify focus returns to the trigger button.
            </p>
          </Dialog>
        </CardContent>
      </Card>

      {/* 8. Feedback, Loading & Error states */}
      <Card>
        <CardHeader>
          <CardTitle>8. Alerts, Loading &amp; Error States</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Alert variant="info" title="Informational notice">
            Component preview data is illustrative only.
          </Alert>
          <div className="flex items-center gap-4">
            <Spinner size="md" label="Sample loading" />
            <Skeleton className="h-6 w-48" />
          </div>
          <ErrorState
            title="Sample error presentation"
            description="Demonstrates how backend or network errors appear."
            onRetry={() => undefined}
          />
          <EmptyState
            icon={<Bell className="w-5 h-5" />}
            title="No sample alerts"
            description="Empty-state component demonstration."
          />
        </CardContent>
      </Card>
    </div>
  );
}
