import React from 'react';
import { Menu, Transition } from '@headlessui/react';
import { ChevronDown, Check } from 'lucide-react';
import { clsx } from 'clsx';
import { useStore, SUPPORTED_ASSETS } from '../store/useStore';
import { AssetType, Asset } from '../types';

const CATEGORIES: { id: AssetType; label: string }[] = [
  { id: 'a_share', label: 'A股' },
  { id: 'crypto', label: '加密货币' },
  { id: 'us_stock', label: '美股' },
  { id: 'hk_stock', label: '港股' },
  { id: 'metals', label: '贵金属' },
];

export const AssetSelector: React.FC = () => {
  const { selectedAsset, setAsset, resetPredictions } = useStore();

  const handleAssetChange = (asset: Asset) => {
    setAsset(asset);
    resetPredictions();
  };

  return (
    <div className="flex gap-4 z-10">
      {/* Category & Asset Combined or Separate? 
          Let's do a grouped selector or two dropdowns. 
          For simplicity and better UX: Two Dropdowns. 
          1. Category 
          2. Asset within Category 
      */}
      
      {/* Asset Selection (Grouped by Category in logic, but flattened here for simplicity? 
         Or just iterate categories and show assets. 
         Let's do a smart dropdown that shows current category assets or allows switching category.
      */}

      <Menu as="div" className="relative inline-block text-left">
        <Menu.Button className="inline-flex w-full justify-center gap-x-1.5 rounded-md bg-slate-800 px-3 py-2 text-sm font-semibold text-white shadow-sm ring-1 ring-inset ring-slate-700 hover:bg-slate-700">
          {selectedAsset.displayName}
          <ChevronDown className="-mr-1 h-5 w-5 text-slate-400" aria-hidden="true" />
        </Menu.Button>

        <Transition
          as={React.Fragment}
          enter="transition ease-out duration-100"
          enterFrom="transform opacity-0 scale-95"
          enterTo="transform opacity-100 scale-100"
          leave="transition ease-in duration-75"
          leaveFrom="transform opacity-100 scale-100"
          leaveTo="transform opacity-0 scale-95"
        >
          <Menu.Items className="absolute left-0 z-20 mt-2 w-56 origin-top-right divide-y divide-slate-700 rounded-md bg-slate-800 shadow-lg ring-1 ring-black ring-opacity-5 focus:outline-none max-h-96 overflow-y-auto">
            {CATEGORIES.map((category) => (
              <div key={category.id} className="py-1">
                <div className="px-3 py-1 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  {category.label}
                </div>
                {SUPPORTED_ASSETS[category.id].map((asset) => (
                  <Menu.Item key={asset.name}>
                    {({ active }) => (
                      <button
                        onClick={() => handleAssetChange(asset)}
                        className={clsx(
                          active ? 'bg-slate-700 text-white' : 'text-slate-300',
                          'group flex w-full items-center px-4 py-2 text-sm'
                        )}
                      >
                        {asset.displayName}
                        {selectedAsset.name === asset.name && selectedAsset.type === asset.type && (
                          <Check className="ml-auto h-4 w-4 text-cyan-400" />
                        )}
                      </button>
                    )}
                  </Menu.Item>
                ))}
              </div>
            ))}
          </Menu.Items>
        </Transition>
      </Menu>
    </div>
  );
};
