import { useCallback, useEffect, useState, type FormEvent, type ReactElement } from 'react';
import { Trash2, UserPlus } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { ElderLayout } from '@/components/layout/ElderLayout';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { apiDelete, apiGet, apiPost } from '@/services/apiClient';
import type { TrustedContact } from '@/types/api';

/**
 * Trusted contacts management page.
 * Displays masked phone numbers only and reminds users about caller ID spoofing.
 */
export function TrustedContactsPage(): ReactElement {
  const { t } = useTranslation('contacts');

  const [contacts, setContacts] = useState<TrustedContact[]>([]);
  const [displayName, setDisplayName] = useState('');
  const [relationship, setRelationship] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadContacts = useCallback(async () => {
    const res = await apiGet<{ contacts: TrustedContact[] }>('/trusted-contacts');
    if (res.ok && Array.isArray(res.data.contacts)) {
      setContacts(res.data.contacts);
    } else if (!res.ok) {
      setError(res.error);
    }
  }, []);

  useEffect(() => {
    void loadContacts();
  }, [loadContacts]);

  const handleAdd = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    const res = await apiPost<TrustedContact>('/trusted-contacts', {
      display_name: displayName.trim(),
      relationship: relationship.trim(),
      phone_number: phoneNumber.trim(),
    });
    setSubmitting(false);

    if (!res.ok) {
      setError(res.error);
      return;
    }

    setDisplayName('');
    setRelationship('');
    setPhoneNumber('');
    await loadContacts();
  };

  const handleRemove = async (contactId: string): Promise<void> => {
    setError(null);
    const res = await apiDelete<TrustedContact>(`/trusted-contacts/${contactId}`);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    await loadContacts();
  };

  return (
    <ElderLayout
      wide
      title={t('title')}
      backTo="/protect"
      backLabel={t('backLabel')}
    >
      <Alert variant="info" title={t('spoofingNotice.title')}>
        {t('spoofingNotice.body')}
      </Alert>

      {error && (
        <Alert variant="danger" role="alert">
          {error}
        </Alert>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle as="h2">{t('addForm.title')}</CardTitle>
            <CardDescription>{t('addForm.description')}</CardDescription>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={(e) => {
                void handleAdd(e);
              }}
              className="space-y-4"
            >
              <Input
                id="contact-name"
                label={t('fields.displayName')}
                required
                value={displayName}
                onChange={(e) => {
                  setDisplayName(e.target.value);
                }}
              />
              <Input
                id="contact-relationship"
                label={t('fields.relationship')}
                required
                value={relationship}
                onChange={(e) => {
                  setRelationship(e.target.value);
                }}
              />
              <Input
                id="contact-phone"
                label={t('fields.phone')}
                description={t('fields.phoneHint')}
                required
                value={phoneNumber}
                onChange={(e) => {
                  setPhoneNumber(e.target.value);
                }}
              />
              <Button
                type="submit"
                size="lg"
                fullWidth
                loading={submitting}
                leftIcon={<UserPlus className="w-4 h-4" />}
              >
                {t('addForm.submit')}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle as="h2">{t('list.title')}</CardTitle>
          </CardHeader>
          <CardContent>
            {contacts.length === 0 ? (
              <p className="text-sm text-text-secondary">{t('list.empty')}</p>
            ) : (
              <ul className="space-y-3">
                {contacts.map((contact) => (
                  <li
                    key={contact.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-3.5"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-text-primary">
                          {contact.display_name}
                        </span>
                        <Badge variant="neutral">{contact.relationship}</Badge>
                      </div>
                      <p className="font-mono text-sm text-text-secondary">
                        {contact.masked_phone}
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="destructive"
                      size="sm"
                      onClick={() => {
                        void handleRemove(contact.id);
                      }}
                      leftIcon={<Trash2 className="w-4 h-4" />}
                    >
                      {t('list.remove')}
                    </Button>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </ElderLayout>
  );
}
