import { useState } from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi } from 'vitest';
import { Bell, Plus, ShieldCheck } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { IconButton } from '@/components/ui/IconButton';
import { Input } from '@/components/ui/Input';
import { Checkbox } from '@/components/ui/Checkbox';
import { Switch } from '@/components/ui/Switch';
import { Dialog } from '@/components/ui/Dialog';
import { Alert } from '@/components/ui/Alert';
import { ErrorState } from '@/components/feedback/ErrorState';
import { EmptyState } from '@/components/feedback/EmptyState';
import { StatusIndicator } from '@/components/safety/StatusIndicator';
import { ElderActionButton } from '@/components/accessibility/ElderActionButton';
import { VoiceActionButton } from '@/components/safety/VoiceActionButton';

function DialogHarness() {
  const [open, setOpen] = useState(false);
  return (
    <div>
      <Button onClick={() => { setOpen(true); }}>Open dialog</Button>
      <Dialog
        open={open}
        onOpenChange={setOpen}
        title="Confirm action"
        description="Sample dialog description."
      >
        <p>Dialog content</p>
      </Dialog>
    </div>
  );
}

describe('UI Primitives & Components', () => {
  it('Button blocks clicks when disabled or loading', async () => {
    const onClick = vi.fn();
    render(
      <div>
        <Button onClick={onClick} disabled>Disabled</Button>
        <Button onClick={onClick} loading loadingText="Saving">Save</Button>
      </div>,
    );

    await userEvent.click(screen.getByRole('button', { name: 'Disabled' }));
    await userEvent.click(screen.getByRole('button', { name: 'Saving' }));
    expect(onClick).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Saving' })).toHaveAttribute('aria-busy', 'true');
  });

  it('IconButton requires and exposes aria-label', async () => {
    const onClick = vi.fn();
    render(<IconButton aria-label="Add contact" icon={<Plus />} onClick={onClick} />);
    await userEvent.click(screen.getByRole('button', { name: 'Add contact' }));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it('Input associates label and announces errors', () => {
    render(<Input label="Phone label" error="Required field" required />);
    const input = screen.getByLabelText(/Phone label/i);
    expect(input).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByRole('alert')).toHaveTextContent('Required field');
  });

  it('Checkbox and Switch toggle accessible state', async () => {
    const onSwitch = vi.fn();
    render(
      <div>
        <Checkbox label="Accept consent" />
        <Switch checked={false} onCheckedChange={onSwitch} label="High contrast" />
      </div>,
    );

    const cb = screen.getByRole('checkbox', { name: 'Accept consent' });
    expect(cb).not.toBeChecked();
    await userEvent.click(cb);
    expect(cb).toBeChecked();

    const sw = screen.getByRole('switch', { name: 'High contrast' });
    expect(sw).toHaveAttribute('aria-checked', 'false');
    await userEvent.click(sw);
    expect(onSwitch).toHaveBeenCalledWith(true);
  });

  it('Dialog opens, closes on Escape, and restores focus', async () => {
    render(<DialogHarness />);
    const trigger = screen.getByRole('button', { name: 'Open dialog' });
    await userEvent.click(trigger);
    expect(screen.getByRole('dialog')).toBeInTheDocument();

    await userEvent.keyboard('{Escape}');
    await waitFor(() => {
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
      expect(trigger).toHaveFocus();
    });
  });

  it('Alert, ErrorState, EmptyState, StatusIndicator, ElderActionButton, VoiceActionButton render properly', async () => {
    const onRetry = vi.fn();
    render(
      <div>
        <Alert variant="warning" title="Notice">Sample warning</Alert>
        <ErrorState title="Failed" description="Server down" onRetry={onRetry} />
        <EmptyState icon={<Bell />} title="No alerts" description="All clear" />
        <StatusIndicator status="not_implemented" />
        <ElderActionButton label="End call safely" icon={<ShieldCheck />} />
        <VoiceActionButton label="Microphone unavailable" state="unavailable" />
      </div>,
    );

    expect(screen.getByText('Sample warning')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(onRetry).toHaveBeenCalledTimes(1);
    expect(screen.getByText('No alerts')).toBeInTheDocument();
    expect(screen.getByText('Not implemented')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /End call safely/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Microphone unavailable' })).toBeDisabled();
  });
});
